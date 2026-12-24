# -*- coding: utf-8 -*-
"""ГидроМаркет — десктопный клиент интернет-магазина (Tkinter + FastAPI).

Запуск (из корня проекта, в двух окнах терминала):
    1) python -m backend.main
    2) python -m desktop.hydromarket_desktop

Клиент обращается к API по адресу http://127.0.0.1:8000.
"""
from __future__ import annotations
from typing import Optional
import io
import json
import re
import sys
import tkinter as tk
import tkinter.font as tkfont
import urllib.request
from pathlib import Path
from tkinter import messagebox, ttk

from .api_client import ApiClient, ApiError

try:
    from PIL import Image, ImageTk
    PIL_OK = True
except Exception:  # noqa: BLE001
    PIL_OK = False


# --------------------------------------------------------------------------- #
#  Пути и константы
# --------------------------------------------------------------------------- #

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
IMG_DIR = DATA_DIR / "images"
DATA_DIR.mkdir(parents=True, exist_ok=True)
IMG_DIR.mkdir(parents=True, exist_ok=True)
CART_FILE = DATA_DIR / "cart.json"

INK = "#14212a"
MUTED = "#748087"
LINE = "#e7ebec"
ORANGE = "#e87531"
GREEN = "#57886c"
RED = "#c85630"
PAPER = "#ffffff"
SOFT = "#f4f5f5"
CHIP_BG = "#f2f4f4"
CHIP_ACTIVE = "#19242c"
DARK_BUTTON = "#18242c"

CATEGORIES = [
    "Все товары",
    "Гидравлические тележки",
    "Ножничные тележки",
    "Весовые тележки",
    "Запчасти",
]

GLYPHS = {
    "Гидравлические тележки": "▤",
    "Ножничные тележки": "⬆",
    "Весовые тележки": "⚖",
    "Запчасти": "⚙",
}

MAX_QTY = 20


def money(value) -> str:
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        number = 0.0
    text = f"{number:,.0f}".replace(",", "\u00a0")
    return f"{text}\u00a0₽"


class HydroMarket(tk.Tk):
    def __init__(self, api_url: str = "http://127.0.0.1:8000"):
        super().__init__()
        self.title("ГидроМаркет — интернет-магазин складской техники")
        self.geometry("1320x860")
        self.minsize(1040, 660)
        self.configure(bg=PAPER)

        self.family = self._pick_family()
        self.api = ApiClient(api_url)
        self.api_online = False

        self._photos: dict[str, object] = {}
        self._cards: list[tuple[tk.Frame, list[tk.Label]]] = []
        self._cols = 0
        self._toast_job = None

        self._cart_win: tk.Toplevel | None = None
        self._cart_title: tk.Label | None = None
        self._cart_body: tk.Frame | None = None
        self._cart_footer: tk.Frame | None = None

        self.catalog: list[dict] = []
        self.cart = self._load_cart()

        self.category = "Все товары"
        self.search_var = tk.StringVar()
        self._chip_buttons: dict[str, tk.Button] = {}

        self._build_ui()
        self._update_cart_button()
        self._set_category("Все товары", render=False)
        self._load_products()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # --------------------------- инфраструктура --------------------------- #

    def _pick_family(self) -> str:
        available = set(tkfont.families(self))
        for candidate in ("Manrope", "Segoe UI", "SF Pro Display", "Helvetica Neue", "DejaVu Sans", "Arial"):
            if candidate in available:
                return candidate
        return "TkDefaultFont"

    def _font(self, size: int, weight: str = "normal"):
        return (self.family, size, weight)

    @staticmethod
    def _load_json(path: Path, default):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return default

    @staticmethod
    def _save_json(path: Path, data) -> None:
        try:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
        except Exception as exc:
            messagebox.showerror("ГидроМаркет", f"Не удалось сохранить данные:\n{exc}")

    def _load_cart(self) -> dict:
        raw = self._load_json(CART_FILE, {}) or {}
        if not isinstance(raw, dict):
            return {}
        result: dict[str, dict] = {}
        for pid, value in raw.items():
            if isinstance(value, dict) and "quantity" in value and "name" in value:
                result[str(pid)] = {
                    "name": str(value.get("name") or "Товар"),
                    "price": float(value.get("price") or 0),
                    "category": str(value.get("category") or "Гидравлические тележки"),
                    "quantity": max(1, min(MAX_QTY, int(value.get("quantity") or 1))),
                }
        return result

    # ------------------------------ UI ----------------------------------- #

    def _build_ui(self) -> None:
        top = tk.Frame(self, bg=SOFT, height=28)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="Складская техника для вашего бизнеса",
                 bg=SOFT, fg=MUTED, font=self._font(9)).pack(side="left", padx=28, pady=5)
        tk.Label(top, text="Доставка по России   ·   Подбор и консультация",
                 bg=SOFT, fg=MUTED, font=self._font(9)).pack(side="right", padx=28, pady=5)

        head = tk.Frame(self, bg=PAPER)
        head.pack(fill="x", padx=28, pady=14)
        head.grid_columnconfigure(1, weight=1)

        brand = tk.Frame(head, bg=PAPER)
        brand.grid(row=0, column=0, sticky="w", padx=(0, 24))
        mark = tk.Frame(brand, bg=PAPER)
        mark.pack(anchor="w")
        tk.Label(mark, text="ГИДРО", bg=PAPER, fg=INK, font=self._font(17, "bold")).pack(side="left")
        tk.Label(mark, text="МАРКЕТ", bg=PAPER, fg=ORANGE, font=self._font(17, "bold")).pack(side="left")
        tk.Label(brand, text="СКЛАДСКАЯ ТЕХНИКА",
                 bg=PAPER, fg="#879196", font=self._font(7, "bold")).pack(anchor="w", pady=(2, 0))

        search_box = tk.Frame(head, bg=PAPER, highlightthickness=1,
                              highlightbackground=LINE, highlightcolor=ORANGE)
        search_box.grid(row=0, column=1, sticky="ew")
        entry = tk.Entry(search_box, textvariable=self.search_var, relief="flat", bd=0,
                         bg=PAPER, fg=INK, font=self._font(11), insertbackground=INK)
        entry.pack(side="left", fill="both", expand=True, padx=14, pady=10)
        entry.bind("<Return>", lambda _e: self._apply_search())
        tk.Button(search_box, text="Найти", command=self._apply_search,
                  bg=PAPER, fg=INK, relief="flat", bd=0, cursor="hand2",
                  font=self._font(10, "bold"), activebackground=SOFT).pack(side="right", padx=8)

        self.cart_btn = tk.Button(head, text="Корзина", command=self.open_cart,
                                  bg=PAPER, fg=INK, relief="flat", bd=0, cursor="hand2",
                                  font=self._font(11, "bold"), activebackground=SOFT)
        self.cart_btn.grid(row=0, column=2, sticky="e", padx=(24, 0))

        nav = tk.Frame(self, bg=PAPER)
        nav.pack(fill="x", padx=28)
        tk.Frame(nav, bg=LINE, height=1).pack(fill="x")
        row = tk.Frame(nav, bg=PAPER)
        row.pack(fill="x", pady=10)

        for category in CATEGORIES:
            button = tk.Button(row, text=category, relief="flat", bd=0, cursor="hand2",
                               font=self._font(9, "bold"), padx=12, pady=7,
                               command=lambda c=category: self._set_category(c))
            button.pack(side="left", padx=(0, 8))
            self._chip_buttons[category] = button

        tk.Button(row, text="＋ Импорт прайс-листа", command=self.open_import,
                  bg=PAPER, fg=ORANGE, relief="flat", bd=0, cursor="hand2",
                  font=self._font(9, "bold"), activebackground=SOFT).pack(side="right")

        self.status = tk.Label(self, text="", bg=PAPER, fg=MUTED,
                               font=self._font(9), anchor="w")
        self.status.pack(side="bottom", fill="x", padx=28, pady=(6, 10))

        body = tk.Frame(self, bg=PAPER)
        body.pack(fill="both", expand=True, padx=(22, 10), pady=(6, 0))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(body, bg=PAPER, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.inner = tk.Frame(self.canvas, bg=PAPER)
        self._inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", lambda _e: self._bind_wheel(True))
        self.canvas.bind("<Leave>", lambda _e: self._bind_wheel(False))

    # ---------------------------- прокрутка -------------------------------- #

    def _bind_wheel(self, enable: bool) -> None:
        if enable:
            self.canvas.bind_all("<MouseWheel>", self._on_wheel)
            self.canvas.bind_all("<Button-4>", self._on_wheel)
            self.canvas.bind_all("<Button-5>", self._on_wheel)
        else:
            self.canvas.unbind_all("<MouseWheel>")
            self.canvas.unbind_all("<Button-4>")
            self.canvas.unbind_all("<Button-5>")

    def _on_wheel(self, event) -> None:
        if getattr(event, "num", None) == 4:
            delta = -1
        elif getattr(event, "num", None) == 5:
            delta = 1
        else:
            delta = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(delta, "units")

    def _on_inner_configure(self, _event=None) -> None:
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=bbox)

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfigure(self._inner_id, width=event.width)
        self._relayout()

    # ------------------------- загрузка каталога --------------------------- #

    def _clear_inner(self) -> None:
        for child in self.inner.winfo_children():
            child.destroy()
        self._cards = []

    def _load_products(self) -> None:
        self._clear_inner()
        loading = tk.Frame(self.inner, bg=PAPER)
        loading.grid(row=0, column=0, columnspan=4, pady=60)
        tk.Label(loading, text="Загружаем каталог…", bg=PAPER, fg=MUTED,
                 font=self._font(11)).pack()
        self.update_idletasks()

        query = self.search_var.get().strip() or None
        cat = None if self.category == "Все товары" else self.category
        try:
            self.catalog = self.api.get_catalog(category=cat, q=query)
            self.api_online = True
        except ApiError as exc:
            self.api_online = False
            self.catalog = []
            self._clear_inner()
            self._show_api_error(str(exc))
            self._update_status()
            return

        self._render_cards()
        self._update_status()

    def _show_api_error(self, message: str) -> None:
        box = tk.Frame(self.inner, bg=PAPER)
        box.grid(row=0, column=0, columnspan=4, pady=40)
        tk.Label(box, text="Сервер недоступен", bg=PAPER, fg=INK,
                 font=self._font(15, "bold")).pack()
        tk.Label(box, text=message, bg=PAPER, fg=MUTED, font=self._font(10),
                 wraplength=520, justify="center").pack(pady=(6, 4))
        tk.Label(
            box,
            text=(f"Запустите backend:\n    python -m backend.main\n"
                  f"и нажмите «Повторить».\n\nАдрес API: {self.api.base_url}"),
            bg=PAPER, fg=MUTED, font=self._font(9), justify="center",
        ).pack(pady=(0, 12))
        tk.Button(box, text="Повторить", command=self._load_products,
                  bg=ORANGE, fg="white", relief="flat", bd=0,
                  font=self._font(10, "bold"), cursor="hand2",
                  padx=22, pady=8).pack()

    # ------------------------------ карточки ------------------------------- #

    def _photo_for(self, url):
        if not PIL_OK or not url:
            return None
        if url in self._photos:
            return self._photos[url]
        try:
            key = re.sub(r"[^a-zA-Z0-9]+", "_", url)[-60:] + ".png"
            path = IMG_DIR / key
            if not path.exists():
                if url.startswith(("http://", "https://")):
                    request = urllib.request.Request(
                        url, headers={"User-Agent": "HydroMarketDesktop/2.0"}
                    )
                    with urllib.request.urlopen(request, timeout=8) as response:
                        data = response.read()
                else:
                    data = Path(url).read_bytes()
                image = Image.open(io.BytesIO(data)).convert("RGB")
                image.thumbnail((320, 320))
                image.save(path)
            photo = ImageTk.PhotoImage(Image.open(path))
            self._photos[url] = photo
            return photo
        except Exception:
            self._photos[url] = None
            return None

    def _make_card(self, product: dict):
        labels: list[tk.Label] = []
        card = tk.Frame(self.inner, bg=PAPER, highlightthickness=1, highlightbackground=LINE)

        visual = tk.Frame(card, bg="#eef3f0", height=150)
        visual.pack(fill="x")
        visual.pack_propagate(False)

        photo = self._photo_for(product.get("image"))
        if photo is not None:
            tk.Label(visual, image=photo, bg="#eef3f0").pack(expand=True)
        else:
            glyph = GLYPHS.get(product["category"], "▦")
            tk.Label(visual, text=glyph, bg="#eef3f0", fg="#9fb0ab",
                     font=self._font(46)).pack(expand=True)

        if product.get("badge"):
            tk.Label(visual, text=product["badge"], bg=PAPER, fg=ORANGE,
                     font=self._font(7, "bold"), padx=6, pady=3).place(x=10, y=10)

        info = tk.Frame(card, bg=PAPER)
        info.pack(fill="both", expand=True, padx=14, pady=12)

        tk.Label(info, text=product["category"].upper(), bg=PAPER, fg="#8d979c",
                 font=self._font(7, "bold"), anchor="w").pack(fill="x")

        name = tk.Label(info, text=product["name"], bg=PAPER, fg=INK,
                        font=self._font(10, "bold"), anchor="w", justify="left")
        name.pack(fill="x", pady=(6, 4))
        labels.append(name)

        description = tk.Label(info, text=product.get("description") or "Надёжная техника для склада",
                               bg=PAPER, fg="#7f8a90", font=self._font(9),
                               anchor="w", justify="left")
        description.pack(fill="x")
        labels.append(description)

        price_row = tk.Frame(info, bg=PAPER)
        price_row.pack(fill="x", pady=(12, 0))
        tk.Label(price_row, text=money(product["price"]), bg=PAPER, fg=INK,
                 font=self._font(13, "bold")).pack(side="left")
        tk.Label(price_row, text="● В наличии", bg=PAPER, fg=GREEN,
                 font=self._font(8)).pack(side="right")

        actions = tk.Frame(info, bg=PAPER)
        actions.pack(fill="x", pady=(10, 0))
        tk.Button(actions, text="В корзину",
                  command=lambda p=product: self.add_to_cart(p),
                  bg=DARK_BUTTON, fg="white", activebackground=ORANGE,
                  activeforeground="white", relief="flat", bd=0,
                  font=self._font(9, "bold"), cursor="hand2", pady=7
                  ).pack(side="left", fill="x", expand=True)
        tk.Button(actions, text="↗",
                  command=lambda p=product: self.show_details(p),
                  bg=PAPER, fg="#68747a", relief="flat", bd=0,
                  highlightthickness=1, highlightbackground=LINE,
                  font=self._font(11), cursor="hand2", width=3
                  ).pack(side="left", padx=(6, 0))

        return card, labels

    def _render_cards(self) -> None:
        self._clear_inner()
        if not self.catalog:
            empty = tk.Frame(self.inner, bg=PAPER)
            empty.grid(row=0, column=0, columnspan=4, pady=70)
            tk.Label(empty, text="Товаров не найдено", bg=PAPER, fg=INK,
                     font=self._font(15, "bold")).pack()
            tk.Label(empty, text="Измените запрос или выберите другую категорию",
                     bg=PAPER, fg=MUTED, font=self._font(10)).pack(pady=(6, 0))
            return

        for product in self.catalog:
            self._cards.append(self._make_card(product))
        self._relayout()

    def _relayout(self) -> None:
        width = self.canvas.winfo_width()
        if width < 100:
            width = 1120
        cols = max(2, min(5, int((width - 24) // 250)))
        self._cols = cols
        card_width = max(150, int((width - 24) / cols - 42))

        for index, (card, labels) in enumerate(self._cards):
            row, col = divmod(index, cols)
            card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
            for label in labels:
                label.configure(wraplength=card_width)

        for col in range(6):
            if col < cols:
                self.inner.grid_columnconfigure(col, weight=1, uniform="cards")
            else:
                self.inner.grid_columnconfigure(col, weight=0, uniform="")

    # ------------------------ категории и поиск ---------------------------- #

    def _set_category(self, category: str, render: bool = True) -> None:
        self.category = category
        for name, button in self._chip_buttons.items():
            if name == category:
                button.configure(bg=CHIP_ACTIVE, fg="white",
                                 activebackground=CHIP_ACTIVE, activeforeground="white")
            else:
                button.configure(bg=CHIP_BG, fg="#5d6a71",
                                 activebackground="#e6eaeb", activeforeground=INK)
        if render:
            self._load_products()

    def _apply_search(self) -> None:
        self._set_category("Все товары", render=False)
        self._load_products()

    # ------------------------------- корзина ------------------------------- #

    def _update_cart_button(self) -> None:
        count = sum(entry["quantity"] for entry in self.cart.values())
        self.cart_btn.configure(text=f"Корзина · {count}" if count else "Корзина")

    def add_to_cart(self, product: dict) -> None:
        pid = product["id"]
        entry = self.cart.get(pid)
        if entry and entry["quantity"] >= MAX_QTY:
            self._toast(f"Максимум {MAX_QTY} шт. одной позиции")
            return
        if entry:
            entry["quantity"] += 1
        else:
            self.cart[pid] = {
                "name": product["name"],
                "price": float(product["price"]),
                "category": product["category"],
                "quantity": 1,
            }
        self._save_json(CART_FILE, self.cart)
        self._update_cart_button()
        self._refresh_cart_window()
        self._update_status()
        self._toast("Товар добавлен в корзину")

    def change_qty(self, pid: str, delta: int) -> None:
        entry = self.cart.get(pid)
        if not entry:
            return
        new_qty = entry["quantity"] + delta
        if new_qty < 1:
            self.cart.pop(pid, None)
        elif new_qty > MAX_QTY:
            entry["quantity"] = MAX_QTY
        else:
            entry["quantity"] = new_qty
        self._save_json(CART_FILE, self.cart)
        self._update_cart_button()
        self._refresh_cart_window()
        self._update_status()

    def remove_from_cart(self, pid: str) -> None:
        self.cart.pop(pid, None)
        self._save_json(CART_FILE, self.cart)
        self._update_cart_button()
        self._refresh_cart_window()
        self._update_status()

    def clear_cart(self, close_checkout: bool = False) -> None:
        self.cart = {}
        self._save_json(CART_FILE, self.cart)
        self._update_cart_button()
        self._refresh_cart_window()
        self._update_status()
        if not close_checkout:
            self._toast("Корзина очищена")

    def open_cart(self) -> None:
        if self._cart_win is None or not self._cart_win.winfo_exists():
            win = tk.Toplevel(self)
            win.title("Корзина")
            win.geometry("450x640")
            win.configure(bg=PAPER)
            win.transient(self)
            self._cart_win = win

            head = tk.Frame(win, bg=PAPER)
            head.pack(fill="x", padx=20, pady=(18, 8))
            tk.Label(head, text="ВАШ ВЫБОР", bg=PAPER, fg="#899399",
                     font=self._font(8, "bold")).pack(anchor="w")
            self._cart_title = tk.Label(head, text="Корзина", bg=PAPER, fg=INK,
                                        font=self._font(16, "bold"))
            self._cart_title.pack(anchor="w")

            tk.Frame(win, bg=LINE, height=1).pack(fill="x", padx=20)

            self._cart_body = tk.Frame(win, bg=PAPER)
            self._cart_body.pack(fill="both", expand=True, padx=20)

            self._cart_footer = tk.Frame(win, bg=PAPER)
            self._cart_footer.pack(fill="x", padx=20, pady=(8, 18))
        else:
            self._cart_win.deiconify()

        self._cart_win.lift()
        self._refresh_cart_window()

    def _refresh_cart_window(self) -> None:
        if self._cart_win is None or not self._cart_win.winfo_exists():
            return
        for child in self._cart_body.winfo_children():
            child.destroy()
        for child in self._cart_footer.winfo_children():
            child.destroy()

        if not self.cart:
            self._cart_title.configure(text="Корзина")
            tk.Label(self._cart_body, text="Корзина пока пуста.\nДобавьте подходящую тележку.",
                     bg=PAPER, fg="#939b9f", font=self._font(10),
                     justify="center").pack(pady=70)
            return

        count = sum(entry["quantity"] for entry in self.cart.values())
        self._cart_title.configure(text=f"Корзина ({count})")

        total = 0.0
        for pid, entry in list(self.cart.items()):
            quantity = entry["quantity"]
            price = float(entry["price"])
            total += price * quantity

            row = tk.Frame(self._cart_body, bg=PAPER)
            row.pack(fill="x", pady=9)

            tk.Label(row, text=GLYPHS.get(entry["category"], "▦"),
                     bg="#f3f5f4", fg="#5d6a71", font=self._font(18), width=3
                     ).pack(side="left", anchor="n")

            middle = tk.Frame(row, bg=PAPER)
            middle.pack(side="left", fill="x", expand=True, padx=10)

            tk.Label(middle, text=entry["name"], bg=PAPER, fg=INK,
                     font=self._font(9, "bold"), anchor="w", justify="left",
                     wraplength=230).pack(fill="x")
            tk.Label(middle, text=money(price * quantity), bg=PAPER, fg=INK,
                     font=self._font(10, "bold"), anchor="w").pack(fill="x", pady=(3, 0))

            controls = tk.Frame(middle, bg=PAPER)
            controls.pack(anchor="w", pady=(5, 0))
            tk.Button(controls, text="−", width=2, relief="flat", bd=0, bg="#eef1f2",
                      cursor="hand2", command=lambda p=pid: self.change_qty(p, -1)).pack(side="left")
            tk.Label(controls, text=str(quantity), bg=PAPER,
                     font=self._font(9), width=3).pack(side="left")
            tk.Button(controls, text="+", width=2, relief="flat", bd=0, bg="#eef1f2",
                      cursor="hand2", command=lambda p=pid: self.change_qty(p, 1)).pack(side="left")

            tk.Button(row, text="×", relief="flat", bd=0, bg=PAPER, fg="#9ca3a7",
                      font=self._font(12), cursor="hand2",
                      command=lambda p=pid: self.remove_from_cart(p)
                      ).pack(side="right", anchor="n")

        tk.Frame(self._cart_footer, bg=LINE, height=1).pack(fill="x", pady=(0, 12))

        total_row = tk.Frame(self._cart_footer, bg=PAPER)
        total_row.pack(fill="x")
        tk.Label(total_row, text="Итого", bg=PAPER, fg=INK,
                 font=self._font(11, "bold")).pack(side="left")
        tk.Label(total_row, text=money(total), bg=PAPER, fg=INK,
                 font=self._font(13, "bold")).pack(side="right")

        tk.Button(self._cart_footer, text="Оформить заказ →", command=self.open_checkout,
                  bg=ORANGE, fg="white", relief="flat", bd=0,
                  font=self._font(10, "bold"), cursor="hand2", pady=10
                  ).pack(fill="x", pady=(12, 6))
        tk.Button(self._cart_footer, text="Очистить корзину", command=self.clear_cart,
                  bg=PAPER, fg="#899196", relief="flat", bd=0,
                  font=self._font(9), cursor="hand2").pack()

    # ----------------------------- оформление ------------------------------ #

    def open_checkout(self) -> None:
        if not self.cart:
            self._toast("Корзина пуста")
            return
        if not self.api_online:
            self._toast("Сервер недоступен — заказ не отправить")
            return

        win = tk.Toplevel(self)
        win.title("Оформление заказа")
        win.geometry("440x430")
        win.configure(bg=PAPER)
        win.transient(self)
        win.grab_set()

        tk.Label(win, text="ЗАКАЗ ТЕХНИКИ", bg=PAPER, fg="#899399",
                 font=self._font(8, "bold")).pack(anchor="w", padx=24, pady=(22, 0))
        tk.Label(win, text="Оформление заказа", bg=PAPER, fg=INK,
                 font=self._font(16, "bold")).pack(anchor="w", padx=24, pady=(4, 4))
        tk.Label(win, text="Оставьте контакты — менеджер свяжется с вами для подтверждения.",
                 bg=PAPER, fg="#858f94", font=self._font(9),
                 wraplength=370, justify="left").pack(anchor="w", padx=24)

        name_var = tk.StringVar()
        phone_var = tk.StringVar()
        for label, variable in (("Ваше имя", name_var), ("Телефон", phone_var)):
            tk.Label(win, text=label, bg=PAPER, fg="#536069",
                     font=self._font(9, "bold")).pack(anchor="w", padx=24, pady=(14, 4))
            entry = tk.Entry(win, textvariable=variable, relief="flat", bg="#f7f9f9",
                             font=self._font(10), highlightthickness=1,
                             highlightbackground=LINE, highlightcolor=ORANGE)
            entry.pack(fill="x", padx=24, ipady=7)

        message = tk.Label(win, text="", bg=PAPER, fg=RED, font=self._font(9),
                           wraplength=370, justify="left")
        message.pack(anchor="w", padx=24, pady=(12, 0))

        def submit() -> None:
            name = name_var.get().strip()
            phone = phone_var.get().strip()
            if not name:
                message.configure(text="Укажите имя.", fg=RED)
                return
            digits = re.sub(r"\D", "", phone)
            if not 10 <= len(digits) <= 15:
                message.configure(text="Укажите корректный телефон.", fg=RED)
                return

            items = [{"id": pid, "quantity": entry["quantity"]}
                     for pid, entry in self.cart.items()]
            try:
                order = self.api.create_order(name, phone, items)
            except ApiError as exc:
                message.configure(text=str(exc), fg=RED)
                return

            message.configure(text=f"Заявка №{order['number']} принята. Спасибо!", fg=GREEN)
            self.clear_cart(close_checkout=True)
            win.after(1500, win.destroy)

        tk.Button(win, text="Отправить заявку", command=submit,
                  bg=ORANGE, fg="white", relief="flat", bd=0,
                  font=self._font(10, "bold"), cursor="hand2", pady=10
                  ).pack(fill="x", padx=24, pady=(16, 0))

    # ------------------------------- импорт -------------------------------- #

    def open_import(self) -> None:
        if not self.api_online:
            self._toast("Сервер недоступен — импорт не выполнить")
            return

        win = tk.Toplevel(self)
        win.title("Импорт прайс-листа")
        win.geometry("640x560")
        win.configure(bg=PAPER)
        win.transient(self)

        tk.Label(win, text="ПАРСЕР КАТАЛОГА", bg=PAPER, fg="#899399",
                 font=self._font(8, "bold")).pack(anchor="w", padx=24, pady=(22, 0))
        tk.Label(win, text="Импорт прайс-листа", bg=PAPER, fg=INK,
                 font=self._font(16, "bold")).pack(anchor="w", padx=24, pady=(4, 4))
        tk.Label(win,
                 text=("Вставьте HTML страницы поставщика со структурированными карточками "
                       "Product (schema.org JSON-LD). Найденные тележки автоматически попадут "
                       "в общий каталог на сервере."),
                 bg=PAPER, fg="#858f94", font=self._font(9),
                 wraplength=580, justify="left").pack(anchor="w", padx=24)

        text = tk.Text(win, height=16, relief="flat", bg="#f7f9f9", fg=INK,
                       font=self._font(9), highlightthickness=1,
                       highlightbackground=LINE, highlightcolor=ORANGE,
                       insertbackground=INK)
        text.pack(fill="both", expand=True, padx=24, pady=(14, 0))

        message = tk.Label(win, text="", bg=PAPER, fg=RED, font=self._font(9),
                           wraplength=580, justify="left")
        message.pack(anchor="w", padx=24, pady=(10, 0))

        def submit() -> None:
            html = text.get("1.0", "end")
            if not html.strip():
                message.configure(text="Вставьте HTML-код каталога.", fg=RED)
                return
            if len(html) > 1_000_000:
                message.configure(text="Размер HTML ограничен 1 МБ.", fg=RED)
                return
            try:
                result = self.api.import_html(html)
            except ApiError as exc:
                message.configure(text=str(exc), fg=RED)
                return
            imported = int(result.get("imported") or 0)
            if not imported:
                message.configure(text="Карточки schema.org Product не найдены.", fg=RED)
                return
            message.configure(text=f"Добавлено товаров: {imported}", fg=GREEN)
            self._load_products()
            win.after(1200, win.destroy)

        tk.Button(win, text="Разобрать и добавить товары", command=submit,
                  bg=ORANGE, fg="white", relief="flat", bd=0,
                  font=self._font(10, "bold"), cursor="hand2", pady=10
                  ).pack(fill="x", padx=24, pady=(14, 20))

    # ------------------------------ детали --------------------------------- #

    def show_details(self, product: dict) -> None:
        win = tk.Toplevel(self)
        win.title(product["name"])
        win.geometry("460x520")
        win.configure(bg=PAPER)
        win.transient(self)

        visual = tk.Frame(win, bg="#eef3f0", height=170)
        visual.pack(fill="x")
        visual.pack_propagate(False)

        photo = self._photo_for(product.get("image"))
        if photo is not None:
            tk.Label(visual, image=photo, bg="#eef3f0").pack(expand=True)
        else:
            tk.Label(visual, text=GLYPHS.get(product["category"], "▦"),
                     bg="#eef3f0", fg="#9fb0ab", font=self._font(50)).pack(expand=True)

        body = tk.Frame(win, bg=PAPER)
        body.pack(fill="both", expand=True, padx=24, pady=18)

        tk.Label(body, text=product["category"].upper(), bg=PAPER, fg="#899399",
                 font=self._font(8, "bold")).pack(anchor="w")
        tk.Label(body, text=product["name"], bg=PAPER, fg=INK,
                 font=self._font(15, "bold"), anchor="w", justify="left",
                 wraplength=400).pack(anchor="w", pady=(6, 8))
        tk.Label(body, text=product.get("description") or "Надёжная техника для склада.",
                 bg=PAPER, fg="#7f8a90", font=self._font(10),
                 anchor="w", justify="left", wraplength=400).pack(anchor="w")
        tk.Label(body, text=money(product["price"]), bg=PAPER, fg=INK,
                 font=self._font(17, "bold")).pack(anchor="w", pady=(18, 0))

        def add() -> None:
            self.add_to_cart(product)
            win.destroy()

        tk.Button(body, text="Добавить в корзину", command=add,
                  bg=ORANGE, fg="white", relief="flat", bd=0,
                  font=self._font(10, "bold"), cursor="hand2", pady=11
                  ).pack(fill="x", pady=(20, 0))

    # --------------------------- статус и тосты ---------------------------- #

    def _update_status(self) -> None:
        self._toast_job = None
        count = sum(entry["quantity"] for entry in self.cart.values())
        api = "online" if self.api_online else "offline"
        color = MUTED if self.api_online else RED
        self.status.configure(
            text=f"API: {api}  ·  Каталог: {len(self.catalog)}  ·  Корзина: {count}",
            fg=color,
        )

    def _toast(self, text: str) -> None:
        self.status.configure(text=text, fg=ORANGE)
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self._toast_job = self.after(2500, self._update_status)

    def _on_close(self) -> None:
        self._save_json(CART_FILE, self.cart)
        self.destroy()


def main() -> None:
    if sys.platform == "win32":
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001
            pass

    app = HydroMarket()
    app.mainloop()


if __name__ == "__main__":
    main()