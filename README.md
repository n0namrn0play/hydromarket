
# ГидроМаркет — складская техника

Учебный проект интернет-витрины складской техники: гидравлические, ножничные
и весовые тележки, а также запчасти.

В проекте две реализации:

1. **Веб-версия** — `index.html`, `style.css`, `app.js`, `server.js`.
2. **Десктопная версия на Tkinter** — `desktop/hydromarket_desktop.py`
   (полностью автономная, не требует сервера и базы данных).

---

## Как запустить локально

### Вариант 1. Десктопная версия (рекомендуется для быстрой проверки)

Требуется только Python 3.10+.

```powershell
cd C:\Users\podym\Downloads\project_v5
python -m desktop.hydromarket_desktop
```

Если нужна загрузка картинок товаров из интернета:

```powershell
pip install pillow
python -m desktop.hydromarket_desktop
```

Что умеет десктопная версия:
- каталог с категориями, поиском и карточками;
- корзина с изменением количества и очисткой;
- оформление заказа с сохранением в `desktop/data/orders.json`;
- импорт прайс-листа HTML (schema.org JSON-LD Product);
- локальное хранение каталога, корзины и заказов в `desktop/data/`.

Данные создаются автоматически при первом запуске в папке `desktop/data/`.

---

### Вариант 2. Веб-версия (статическая часть)

Запуск локального HTTP-сервера:

```powershell
cd C:\Users\podym\Downloads\project_v5
python -m http.server 8000
```

Затем открыть в браузере:

```text
http://localhost:8000
```

Откроется интерфейс магазина: шапка, категории, поиск, корзина, модальные окна.

**Важно:** `server.js` написан под Cloudflare Workers (D1 SQLite). Поэтому при
простом `python -m http.server` запросы `/api/catalog`, `/api/orders`,
`/api/account` возвращают 404 — это ожидаемо, поскольку локальный статический
сервер не исполняет `server.js`. Для проверки интерфейса без бэкенда
используйте десктопную версию (вариант 1).

---

### Вариант 3. Веб-версия с API (Cloudflare Workers, при наличии Wrangler)

```powershell
npm install -g wrangler
wrangler dev
```

Требуется настроенное D1-хранилище и привязка `env.DB` в `wrangler.toml`.
Схема таблиц определена в `server.js` (`export const schema`).

---
