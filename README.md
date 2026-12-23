# ГидроМаркет — интернет-магазин складской техники

Учебный проект интернет-магазина: **FastAPI + SQLite** (сервер) и **Tkinter**
(десктопный клиент). Каталог и заказы хранятся в базе данных на сервере;
клиент обращается к API по HTTP.

---

## Установка

Требуется Python 3.10+.

```powershell
cd C:\Users\podym\Downloads\project_v5
pip install -r requirements.txt
```

Если PowerShell не видит `pip`, используйте:

```powershell
python -m pip install -r requirements.txt
```

---

## Запуск

Нужны **два окна терминала** (или дважды запустить `.bat`-файлы).

### Терминал 1 — сервер

```powershell
python -m backend.main
```

Сервер поднимется на `http://127.0.0.1:8000`.
При первом запуске автоматически создастся база
`backend/hydromarket.db` и заполнится 12 товарами.

Проверить API можно в браузере:

- `http://127.0.0.1:8000/docs` — интерактивная документация Swagger UI
- `http://127.0.0.1:8000/api/health` — проверка доступности
- `http://127.0.0.1:8000/api/catalog` — список товаров

### Терминал 2 — клиент

```powershell
python -m desktop.hydromarket_desktop
```

Откроется окно магазина. Внизу — строка состояния `API: online · Каталог: N · Корзина: M`.
Если сервер не запущен, покажется экран «Сервер недоступен» с кнопкой «Повторить».

### Ярлыки (Windows)

Двойной клик по `run_backend.bat` и `run_desktop.bat` в корне проекта — то же самое.

---

## API

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/health` | проверка доступности |
| GET | `/api/catalog?category=&q=` | список товаров (фильтр по категории и поиск) |
| POST | `/api/orders` | создать заказ (`name`, `phone`, `items`) |
| GET | `/api/orders` | список последних заказов |
| POST | `/api/import` | импорт HTML прайс-листа (schema.org JSON-LD) |

---

## База данных

SQLite-файл: `backend/hydromarket.db`. Создаётся автоматически при старте сервера.

Схема:

- `products(id, name, description, category, price, image, badge, source, created_at)`
- `orders(id, customer_name, phone, items_json, total, created_at)`

Посмотреть содержимое можно через Python:

```powershell
python -c "import sqlite3; c=sqlite3.connect('backend/hydromarket.db'); print(c.execute('SELECT COUNT(*) FROM products').fetchone()); print(c.execute('SELECT id, customer_name, total FROM orders').fetchall())"
```

---

## Что умеет клиент

- каталог с сеткой карточек, категориями и поиском;
- корзина (локально в `desktop/data/cart.json`): количество ±, удаление, очистка, итог;
- оформление заказа с валидацией и отправкой на сервер;
- окно деталей товара;
- импорт прайс-листа HTML: вставка кода → парсинг JSON-LD → загрузка в БД;
- строка статуса с состоянием API.

---

## Структура проекта

```text
project_v5/
├── backend/
│   ├── __init__.py
│   ├── database.py      # SQLite: схема, подключение, начальный каталог
│   ├── parser.py        # Парсер JSON-LD Product
│   ├── schemas.py       # Pydantic-схемы
│   └── main.py          # FastAPI-приложение
├── desktop/
│   ├── __init__.py
│   ├── api_client.py
│   └── hydromarket_desktop.py   # Tkinter UI
├── requirements.txt
├── run_backend.bat
├── run_desktop.bat
├── README.md
├── index.html / style.css / app.js / server.js  # ранняя веб-версия (оставлена для истории)
└── assets/
```

Файлы веб-версии (`index.html`, `style.css`, `app.js`, `server.js`) — предыдущая
статическая версия, оставлена для истории. Актуальная архитектура — **backend + desktop**.
