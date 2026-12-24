"""SQLite: схема, подключение и начальный каталог."""
from __future__ import annotations

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "hydromarket.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'Гидравлические тележки',
    price REAL NOT NULL,
    image TEXT,
    badge TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'demo',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    items_json TEXT NOT NULL,
    total REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);
"""

SEED_PRODUCTS = [
    {"id": "hand-standard", "name": "Гидравлическая тележка AC 25",
     "description": "Грузоподъёмность 2 500 кг · вилы 1150 мм · полиуретановые ролики",
     "category": "Гидравлические тележки", "price": 24900, "image": None, "badge": "ХИТ", "source": "demo"},
    {"id": "hand-premium", "name": "Тележка гидравлическая AC 30 Premium",
     "description": "Усиленная рама · подъём 3 000 кг · полиуретановые рулевые колёса",
     "category": "Гидравлические тележки", "price": 32900, "image": None, "badge": "ПОПУЛЯРНОЕ", "source": "demo"},
    {"id": "hand-short", "name": "Гидравлическая тележка AC 20 Short",
     "description": "Компактные вилы 800 мм для узких палет и тесных проходов",
     "category": "Гидравлические тележки", "price": 27800, "image": None, "badge": "КОМПАКТНАЯ", "source": "demo"},
    {"id": "hand-long", "name": "Тележка длинновильная AC 25L",
     "description": "Вилы 2000 мм для нестандартных и длинномерных грузов",
     "category": "Гидравлические тележки", "price": 45600, "image": None, "badge": "", "source": "demo"},
    {"id": "scissor-1000", "name": "Ножничная тележка Lift 1000",
     "description": "Подъёмная платформа до 800 мм · грузоподъёмность 1 000 кг",
     "category": "Ножничные тележки", "price": 68900, "image": None, "badge": "", "source": "demo"},
    {"id": "scissor-1500", "name": "Ножничная тележка Lift Pro",
     "description": "Грузоподъёмность 1 500 кг · ножничный подъём",
     "category": "Ножничные тележки", "price": 84900, "image": None, "badge": "НОВИНКА", "source": "demo"},
    {"id": "scale-2000", "name": "Весовая тележка Scale 2T",
     "description": "Встроенные весы с точностью ±0,5 кг · грузоподъёмность 2 000 кг",
     "category": "Весовые тележки", "price": 72900, "image": None, "badge": "ВЕСЫ", "source": "demo"},
    {"id": "scale-print", "name": "Весовая тележка Scale Print",
     "description": "Печать этикеток · дисплей с подсветкой · встроенный аккумулятор",
     "category": "Весовые тележки", "price": 96500, "image": None, "badge": "", "source": "demo"},
    {"id": "roller-pu", "name": "Комплект роликов PU 80 мм",
     "description": "Полиуретановые ролики вил · комплект из 4 шт.",
     "category": "Запчасти", "price": 3900, "image": None, "badge": "", "source": "demo"},
    {"id": "wheel-rubber", "name": "Рулевое колесо резиновое",
     "description": "Диаметр 180 мм · износостойкая резина на стальном диске",
     "category": "Запчасти", "price": 2600, "image": None, "badge": "", "source": "demo"},
    {"id": "seal-kit", "name": "Ремкомплект гидроузла AC",
     "description": "Комплект уплотнений и манжет для обслуживания гидроузла",
     "category": "Запчасти", "price": 1450, "image": None, "badge": "", "source": "demo"},
    {"id": "pump-unit", "name": "Гидравлический насос в сборе",
     "description": "Сменный насосный узел для ручных гидравлических тележек",
     "category": "Запчасти", "price": 8900, "image": None, "badge": "", "source": "demo"},
]


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        count = conn.execute("SELECT COUNT(*) AS n FROM products").fetchone()["n"]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO products (id, name, description, category, price, image, badge, source)
                VALUES (:id, :name, :description, :category, :price, :image, :badge, :source)
                """,
                SEED_PRODUCTS,
            )
        conn.commit()
    finally:
        conn.close()