"""FastAPI-приложение: каталог, заказы, импорт (совместимо с Python 3.9)."""
from __future__ import annotations

import json
import sqlite3
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query

from .database import connect, init_db
from .parser import parse_product_html
from .schemas import (
    CatalogResponse,
    ImportIn,
    ImportOut,
    OrderIn,
    OrderOut,
    OrdersResponse,
)

from pathlib import Path

from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parent.parent

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="ГидроМаркет API", version="2.0.0", lifespan=lifespan)


def get_db():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/catalog", response_model=CatalogResponse)
def list_catalog(
    category: Optional[str] = Query(default=None, max_length=60),
    q: Optional[str] = Query(default=None, max_length=100),
    db: sqlite3.Connection = Depends(get_db),
):
    sql = "SELECT id, name, description, category, price, image, badge, source FROM products"
    conditions = []
    params = []
    if category and category != "Все товары":
        conditions.append("category = ?")
        params.append(category)
    if q and q.strip():
        like = f"%{q.strip()}%"
        conditions.append("(name LIKE ? OR description LIKE ?)")
        params.extend([like, like])
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY CASE WHEN badge != '' THEN 0 ELSE 1 END, name"
    rows = db.execute(sql, params).fetchall()
    return {"products": [dict(row) for row in rows]}


@app.post("/api/import", response_model=ImportOut)
def import_catalog(payload: ImportIn, db: sqlite3.Connection = Depends(get_db)):
    products = parse_product_html(payload.html)
    if not products:
        return {"imported": 0}
    db.executemany(
        """
        INSERT INTO products (id, name, description, category, price, image, badge, source)
        VALUES (:id, :name, :description, :category, :price, :image, :badge, :source)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            description = excluded.description,
            category = excluded.category,
            price = excluded.price,
            image = excluded.image,
            badge = excluded.badge,
            source = excluded.source
        """,
        products,
    )
    db.commit()
    return {"imported": len(products)}


@app.post("/api/orders", response_model=OrderOut, status_code=201)
def create_order(payload: OrderIn, db: sqlite3.Connection = Depends(get_db)):
    items = []
    total = 0.0
    for row in payload.items:
        product = db.execute(
            "SELECT id, name, price FROM products WHERE id = ?", (row.id,)
        ).fetchone()
        if product is None:
            raise HTTPException(status_code=409, detail=f"Товар «{row.id}» больше не доступен")
        items.append(
            {
                "id": product["id"],
                "name": product["name"],
                "price": float(product["price"]),
                "quantity": row.quantity,
            }
        )
        total += float(product["price"]) * row.quantity

    cursor = db.execute(
        "INSERT INTO orders (customer_name, phone, items_json, total) VALUES (?, ?, ?, ?)",
        (payload.name, payload.phone, json.dumps(items, ensure_ascii=False), total),
    )
    db.commit()
    order_id = cursor.lastrowid
    created_at = db.execute(
        "SELECT created_at FROM orders WHERE id = ?", (order_id,)
    ).fetchone()["created_at"]
    return {
        "id": order_id,
        "number": order_id,
        "customer_name": payload.name,
        "phone": payload.phone,
        "total": total,
        "created_at": created_at,
        "items": items,
    }


@app.get("/api/orders", response_model=OrdersResponse)
def list_orders(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT id, customer_name, phone, items_json, total, created_at "
        "FROM orders ORDER BY id DESC LIMIT 200"
    ).fetchall()
    orders = []
    for row in rows:
        try:
            items = json.loads(row["items_json"])
        except Exception:
            items = []
        orders.append(
            {
                "id": row["id"],
                "number": row["id"],
                "customer_name": row["customer_name"],
                "phone": row["phone"],
                "total": float(row["total"]),
                "created_at": row["created_at"],
                "items": items,
            }
        )
    return {"orders": orders}

# --- Раздача веб-витрины (index.html, style.css, app.js, assets) ---

app.mount("/assets", StaticFiles(directory=str(ROOT_DIR / "assets")), name="assets")


@app.get("/")
def index_page():
    return FileResponse(ROOT_DIR / "index.html")


@app.get("/style.css")
def style_css():
    return FileResponse(ROOT_DIR / "style.css", media_type="text/css")


@app.get("/app.js")
def app_js():
    return FileResponse(ROOT_DIR / "app.js", media_type="application/javascript")


@app.get("/api/account")
def account_stub():
    return JSONResponse(
        status_code=401,
        content={"error": "Личный кабинет доступен в десктопной версии. Для покупки просто оформите заказ."},
    )

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")