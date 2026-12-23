// Сервер магазина: каталог, импорт JSON-LD, профили, заказы и админка.
export const schema = [
  "CREATE TABLE IF NOT EXISTS products (id TEXT PRIMARY KEY, user_id TEXT, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', category TEXT NOT NULL DEFAULT 'Гидравлические тележки', price REAL NOT NULL, image TEXT, badge TEXT, source TEXT NOT NULL DEFAULT 'demo', updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);",
  "CREATE INDEX IF NOT EXISTS products_category ON products(category);",
  "CREATE TABLE IF NOT EXISTS accounts (user_id TEXT PRIMARY KEY, account_type TEXT NOT NULL, full_name TEXT NOT NULL, company_name TEXT, inn TEXT, kpp TEXT, legal_address TEXT, phone TEXT NOT NULL, email TEXT NOT NULL, password_salt TEXT NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);",
  "CREATE UNIQUE INDEX IF NOT EXISTS accounts_email ON accounts(email);",
  "CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, user_id TEXT NOT NULL, username TEXT, customer_name TEXT NOT NULL, phone TEXT NOT NULL, items_json TEXT NOT NULL, total REAL NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);",
  "CREATE INDEX IF NOT EXISTS orders_user_id ON orders(user_id,id DESC);"
].join("");

const starterProducts = [
  ["hand-standard", "Гидравлическая тележка AC 25", "Грузоподъёмность 2 500 кг · вилы 1150 мм · полиуретановые ролики", "Гидравлические тележки", 24900, "ХИТ"],
  ["hand-premium", "Тележка гидравлическая AC 30 Premium", "Усиленная рама · подъём 3 000 кг · полиуретановые рулевые колёса", "Гидравлические тележки", 32900, "ПОПУЛЯРНОЕ"],
  ["hand-short", "Гидравлическая тележка AC 20 Short", "Компактные вилы 800 мм для узких палет и тесных проходов", "Гидравлические тележки", 27800, "КОМПАКТНАЯ"],
  ["hand-long", "Тележка длинновильная AC 25L", "Вилы 2000 мм для нестандартных и длинномерных грузов", "Гидравлические тележки", 45600, ""],
  ["scissor-1000", "Ножничная тележка Lift 1000", "Подъёмная платформа до 800 мм · грузоподъёмность 1 000 кг", "Ножничные тележки", 68900, ""],
  ["scissor-1500", "Ножничная тележка Lift Pro", "Грузоподъёмность 1 500 кг · ножничный подъём", "Ножничные тележки", 84900, "НОВИНКА"],
  ["scale-2000", "Весовая тележка Scale 2T", "Встроенные весы с точностью ±0,5 кг · грузоподъёмность 2 000 кг", "Весовые тележки", 72900, "ВЕСЫ"],
  ["scale-print", "Весовая тележка Scale Print", "Печать этикеток · дисплей с подсветкой · встроенный аккумулятор", "Весовые тележки", 96500, ""],
  ["roller-pu", "Комплект роликов PU 80 мм", "Полиуретановые ролики вил · комплект из 4 шт.", "Запчасти", 3900, ""],
  ["wheel-rubber", "Рулевое колесо резиновое", "Диаметр 180 мм · износостойкая резина на стальном диске", "Запчасти", 2600, ""],
  ["seal-kit", "Ремкомплект гидроузла AC", "Комплект уплотнений и манжет для обслуживания гидроузла", "Запчасти", 1450, ""],
  ["pump-unit", "Гидравлический насос в сборе", "Сменный насосный узел для ручных гидравлических тележек", "Запчасти", 8900, ""]
];

function cleanText(value, maxLength) {
  if (typeof value !== "string") return "";
  return value.replace(/<[^>]*>/g, " ").replace(/&amp;/g, "&")
    .replace(/&quot;/g, String.fromCharCode(34)).replace(/\s+/g, " ")
    .trim().slice(0, maxLength);
}
function authenticatedUserId(request) {
  const userId = request.headers.get("x-websim-user-id");
  if (!userId || request.headers.get("x-websim-user-is-anonymous") === "true") return null;
  return userId;
}
function validPhone(phone) {
  const digits = phone.replace(/\D/g, "");
  return digits.length >= 10 && digits.length <= 15;
}
function validEmail(email) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email); }
function isProjectOwner(request) {
  const userId = request.headers.get("x-websim-user-id");
  const ownerId = request.headers.get("x-websim-project-owner-id");
  return Boolean(userId && ownerId && userId === ownerId);
}
async function seedCatalog(env) {
  const count = await env.DB.prepare("SELECT COUNT(*) AS n FROM products").first("n");
  if (Number(count) > 0) return;
  const statements = starterProducts.map((product) => env.DB.prepare(
    "INSERT OR IGNORE INTO products (id,name,description,category,price,badge,source) VALUES (?,?,?,?,?,?,'demo')"
  ).bind(...product));
  await env.DB.batch(statements);
}
function publicProfile(row) {
  if (!row) return null;
  return {
    account_type: row.account_type, full_name: row.full_name,
    company_name: row.company_name, inn: row.inn, kpp: row.kpp,
    legal_address: row.legal_address, phone: row.phone,
    email: row.email, created_at: row.created_at
  };
}
function toHex(bytes) {
  return [...new Uint8Array(bytes)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}
function fromHex(value) {
  const bytes = new Uint8Array(value.length / 2);
  for (let index = 0; index < bytes.length; index++) bytes[index] = parseInt(value.slice(index * 2, index * 2 + 2), 16);
  return bytes;
}
async function passwordHash(password, salt) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveBits"]);
  const digest = await crypto.subtle.deriveBits(
    { name: "PBKDF2", hash: "SHA-256", salt: fromHex(salt), iterations: 100000 }, key, 256
  );
  return toHex(digest);
}
async function makePasswordRecord(password) {
  const salt = toHex(crypto.getRandomValues(new Uint8Array(16)));
  return { salt, hash: await passwordHash(password, salt) };
}
function categorizeProduct(name, description) {
  const text = (name + " " + description).toLowerCase();
  if (/ножнич|подъёмн|подъемн|lift/.test(text)) return "Ножничные тележки";
  if (/весов|scale|взвеш/.test(text)) return "Весовые тележки";
  if (/ролик|колес|колёс|ремкомплект|гидроузел|запчаст|манжет|насос/.test(text)) return "Запчасти";
  return "Гидравлические тележки";
}
function productSlug(name) {
  return cleanText(name, 100).toLowerCase().replace(/[^a-zа-яё0-9]+/gi, "-").replace(/^-|-$/g, "").slice(0, 70) || "item";
}
function parseProductHtml(html) {
  const products = new Map();
  const scripts = html.matchAll(/<script[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi);
  function visit(node) {
    if (!node) return;
    if (Array.isArray(node)) { node.forEach(visit); return; }
    if (typeof node !== "object") return;
    const types = Array.isArray(node["@type"]) ? node["@type"] : [node["@type"]];
    if (types.some((type) => String(type).toLowerCase() === "product") && node.name) {
      const offer = Array.isArray(node.offers) ? node.offers[0] : (node.offers || {});
      const price = Number(String(offer.price ?? offer.lowPrice ?? "").replace(/[^0-9.,]/g, "").replace(",", "."));
      const name = cleanText(node.name, 180);
      if (name && Number.isFinite(price) && price > 0) {
        const description = cleanText(node.description || "Складская техника", 240);
        const rawImage = Array.isArray(node.image) ? node.image[0] : node.image;
        const image = typeof rawImage === "string" ? rawImage : rawImage?.url;
        products.set("import-" + productSlug(name), {
          id: "import-" + productSlug(name), name, description,
          category: categorizeProduct(name, description), price,
          image: typeof image === "string" && /^https?:\/\//i.test(image) ? image.slice(0, 500) : null
        });
      }
    }
    Object.values(node).forEach(visit);
  }
  for (const script of scripts) {
    try { visit(JSON.parse(script[1].trim())); } catch { /* пропускаем некорректную карточку */ }
  }
  return [...products.values()].slice(0, 100);
}
function decodeOrderItems(json) {
  try {
    const parsed = JSON.parse(json);
    return Array.isArray(parsed) ? { items: parsed, contact: null } : { items: parsed.items || [], contact: parsed.contact || null };
  } catch { return { items: [], contact: null }; }
}
async function accountForUser(env, userId) {
  return env.DB.prepare("SELECT user_id,account_type,full_name,company_name,inn,kpp,legal_address,phone,email,password_salt,password_hash,created_at FROM accounts WHERE user_id = ?")
    .bind(userId).first();
}
async function verifyOwnerCredentials(request, env, body) {
  if (!isProjectOwner(request)) return null;
  const email = cleanText(body?.email, 160).toLowerCase();
  const password = typeof body?.password === "string" ? body.password : "";
  if (!validEmail(email) || !password) return null;
  const account = await env.DB.prepare("SELECT user_id,password_salt,password_hash FROM accounts WHERE email = ?")
    .bind(email).first();
  if (!account || account.user_id !== request.headers.get("x-websim-user-id")) return null;
  const candidate = await passwordHash(password, account.password_salt);
  return candidate === account.password_hash ? account : null;
}

async function listCatalog(url, env) {
  await seedCatalog(env);
  const category = (url.searchParams.get("category") || "").slice(0, 60);
  const query = (url.searchParams.get("q") || "").trim().slice(0, 100);
  let sql = "SELECT id,name,description,category,price,image,badge,source FROM products";
  const conditions = [];
  const params = [];
  if (category && category !== "Все товары") { conditions.push("category = ?"); params.push(category); }
  if (query) { conditions.push("(name LIKE ? OR description LIKE ?)"); params.push("%" + query + "%", "%" + query + "%"); }
  if (conditions.length) sql += " WHERE " + conditions.join(" AND ");
  sql += " ORDER BY CASE WHEN badge IS NOT NULL AND badge != '' THEN 0 ELSE 1 END, name LIMIT 100";
  const { results } = await env.DB.prepare(sql).bind(...params).all();
  return Response.json({ products: results });
}
async function importCatalog(request, env) {
  const userId = authenticatedUserId(request);
  if (!userId) return Response.json({ error: "Войдите в аккаунт, чтобы сохранить импортированный каталог." }, { status: 401 });
  let body;
  try { body = await request.json(); } catch { return Response.json({ error: "Не удалось прочитать данные импорта." }, { status: 400 }); }
  if (typeof body.html !== "string" || !body.html.trim()) return Response.json({ error: "Вставьте HTML-код каталога." }, { status: 400 });
  if (body.html.length > 1000000) return Response.json({ error: "Размер HTML ограничен 1 МБ." }, { status: 413 });
  const products = parseProductHtml(body.html);
  if (!products.length) return Response.json({ ok: true, imported: 0, message: "Карточки schema.org Product с названием и ценой не найдены." });
  const statements = products.map((product) => env.DB.prepare(
    "INSERT INTO products (id,user_id,name,description,category,price,image,badge,source,updated_at) VALUES (?,?,?,?,?,?,?,?,'import',CURRENT_TIMESTAMP) ON CONFLICT(id) DO UPDATE SET user_id=excluded.user_id,name=excluded.name,description=excluded.description,category=excluded.category,price=excluded.price,image=excluded.image,badge=excluded.badge,source='import',updated_at=CURRENT_TIMESTAMP"
  ).bind(product.id, userId, product.name, product.description, product.category, product.price, product.image, "ИМПОРТ"));
  await env.DB.batch(statements);
  return Response.json({ ok: true, imported: products.length });
}
async function registerAccount(request, env) {
  const userId = authenticatedUserId(request);
  if (!userId) return Response.json({ error: "Сначала войдите в Websim, затем создайте профиль магазина." }, { status: 401 });
  let body;
  try { body = await request.json(); } catch { return Response.json({ error: "Проверьте введённые данные." }, { status: 400 }); }
  const type = body.accountType === "company" ? "company" : "person";
  const fullName = cleanText(body.fullName, 120);
  const email = cleanText(body.email, 160).toLowerCase();
  const phone = cleanText(body.phone, 30);
  const password = typeof body.password === "string" ? body.password : "";
  const company = cleanText(body.companyName, 160);
  const inn = String(body.inn || "").replace(/\D/g, "");
  const kpp = String(body.kpp || "").replace(/\D/g, "");
  const address = cleanText(body.legalAddress, 240);
  if (!fullName || !validEmail(email) || !validPhone(phone) || password.length < 8 || password.length > 128) {
    return Response.json({ error: "Укажите ФИО, корректные телефон и e-mail, пароль от 8 символов." }, { status: 400 });
  }
  if (type === "company" && (!company || ![10, 12].includes(inn.length) || (kpp && kpp.length !== 9) || !address)) {
    return Response.json({ error: "Для юрлица укажите название организации, ИНН (10/12 цифр), юридический адрес и корректный КПП." }, { status: 400 });
  }
  const existing = await env.DB.prepare("SELECT user_id FROM accounts WHERE user_id = ? OR email = ? LIMIT 1").bind(userId, email).first();
  if (existing) return Response.json({ error: existing.user_id === userId ? "Профиль уже создан. Войдите в него." : "Этот e-mail уже используется." }, { status: 409 });
  const credentials = await makePasswordRecord(password);
  await env.DB.prepare(
    "INSERT INTO accounts (user_id,account_type,full_name,company_name,inn,kpp,legal_address,phone,email,password_salt,password_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?)"
  ).bind(userId, type, fullName, type === "company" ? company : null, type === "company" ? inn : null,
    type === "company" && kpp ? kpp : null, type === "company" ? address : null, phone, email,
    credentials.salt, credentials.hash).run();
  return Response.json({ ok: true });
}
async function loginAccount(request, env) {
  const userId = authenticatedUserId(request);
  if (!userId) return Response.json({ error: "Сначала войдите в аккаунт Websim." }, { status: 401 });
  let body;
  try { body = await request.json(); } catch { return Response.json({ error: "Проверьте e-mail и пароль." }, { status: 400 }); }
  const email = cleanText(body.email, 160).toLowerCase();
  const password = typeof body.password === "string" ? body.password : "";
  if (!validEmail(email) || !password) return Response.json({ error: "Введите корректные e-mail и пароль." }, { status: 400 });
  const account = await env.DB.prepare("SELECT user_id,password_salt,password_hash FROM accounts WHERE email = ?").bind(email).first();
  if (!account || account.user_id !== userId || await passwordHash(password, account.password_salt) !== account.password_hash) {
    return Response.json({ error: "Неверные данные входа или профиль привязан к другому аккаунту." }, { status: 401 });
  }
  return Response.json({ ok: true });
}
async function getAccount(request, env) {
  const userId = authenticatedUserId(request);
  if (!userId) return Response.json({ error: "Войдите в аккаунт, чтобы открыть кабинет." }, { status: 401 });
  const profile = await accountForUser(env, userId);
  if (!profile) return Response.json({ profile: null, orders: [] });
  const { results } = await env.DB.prepare("SELECT id,total,created_at,items_json FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 30").bind(userId).all();
  const orders = results.map((order) => {
    const decoded = decodeOrderItems(order.items_json);
    return { id: order.id, total: order.total, created_at: order.created_at, item_count: decoded.items.reduce((sum, item) => sum + Number(item.quantity || 0), 0) };
  });
  return Response.json({ profile: publicProfile(profile), orders });
}
async function createOrder(request, env) {
  const userId = authenticatedUserId(request);
  if (!userId) return Response.json({ error: "Войдите в аккаунт и создайте профиль перед заказом." }, { status: 401 });
  let body;
  try { body = await request.json(); } catch { return Response.json({ error: "Проверьте данные формы." }, { status: 400 }); }
  const profile = await accountForUser(env, userId);
  if (!profile) return Response.json({ error: "Сначала зарегистрируйте профиль в личном кабинете." }, { status: 403 });
  const name = cleanText(body.name, 120) || profile.full_name;
  const phone = cleanText(body.phone, 30) || profile.phone;
  if (!validPhone(phone) || !Array.isArray(body.items) || !body.items.length || body.items.length > 20) {
    return Response.json({ error: "Укажите корректный телефон и товары в корзине." }, { status: 400 });
  }
  await seedCatalog(env);
  const items = [];
  let total = 0;
  for (const row of body.items) {
    const id = typeof row?.id === "string" ? row.id.slice(0, 100) : "";
    const quantity = Number(row?.quantity);
    if (!id || !Number.isInteger(quantity) || quantity < 1 || quantity > 20) return Response.json({ error: "Некорректное количество товара." }, { status: 400 });
    const product = await env.DB.prepare("SELECT id,name,price FROM products WHERE id = ?").bind(id).first();
    if (!product) return Response.json({ error: "Товар больше не доступен. Обновите каталог." }, { status: 409 });
    items.push({ id: product.id, name: product.name, price: Number(product.price), quantity });
    total += Number(product.price) * quantity;
  }
  const contact = { ...publicProfile(profile), full_name: name, phone };
  const result = await env.DB.prepare(
    "INSERT INTO orders (user_id,username,customer_name,phone,items_json,total) VALUES (?,?,?,?,?,?)"
  ).bind(userId, request.headers.get("x-websim-username"), name, phone, JSON.stringify({ items, contact }), total).run();
  return Response.json({ ok: true, orderId: result.meta?.last_row_id, total });
}
async function adminLogin(request, env) {
  if (!isProjectOwner(request)) return Response.json({ error: "Админка доступна только владельцу проекта." }, { status: 403 });
  let body;
  try { body = await request.json(); } catch { return Response.json({ error: "Введите e-mail и пароль профиля." }, { status: 400 }); }
  const account = await verifyOwnerCredentials(request, env, body);
  if (!account) return Response.json({ error: "Неверные данные входа администратора." }, { status: 401 });
  return Response.json({ ok: true });
}
async function adminOrders(request, env) {
  if (!isProjectOwner(request)) return Response.json({ error: "Доступ только владельцу проекта." }, { status: 403 });
  let body;
  try { body = await request.json(); } catch { return Response.json({ error: "Подтвердите вход администратора." }, { status: 401 }); }
  if (!await verifyOwnerCredentials(request, env, body)) return Response.json({ error: "Сессия администратора истекла. Войдите снова." }, { status: 401 });
  const { results } = await env.DB.prepare(
    "SELECT o.id,o.user_id,o.customer_name,o.phone,o.items_json,o.total,o.created_at,a.account_type,a.full_name,a.company_name,a.inn,a.kpp,a.legal_address,a.email,a.phone AS profile_phone FROM orders o LEFT JOIN accounts a ON a.user_id=o.user_id ORDER BY o.id DESC LIMIT 500"
  ).all();
  const orders = results.map((order) => {
    const decoded = decodeOrderItems(order.items_json);
    const profile = {
      account_type: order.account_type, full_name: order.full_name || order.customer_name,
      company_name: order.company_name, inn: order.inn, kpp: order.kpp,
      legal_address: order.legal_address, phone: order.profile_phone || order.phone, email: order.email
    };
    return {
      id: order.id, customer_name: order.customer_name, phone: order.phone,
      total: order.total, created_at: order.created_at,
      contact: decoded.contact || profile, items: decoded.items
    };
  });
  return Response.json({ orders });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (request.method === "GET" && url.pathname === "/api/catalog") return await listCatalog(url, env);
      if (request.method === "POST" && url.pathname === "/api/import") return await importCatalog(request, env);
      if (request.method === "POST" && url.pathname === "/api/account/register") return await registerAccount(request, env);
      if (request.method === "POST" && url.pathname === "/api/account/login") return await loginAccount(request, env);
      if (request.method === "GET" && url.pathname === "/api/account") return await getAccount(request, env);
      if (request.method === "POST" && url.pathname === "/api/orders") return await createOrder(request, env);
      if (request.method === "POST" && url.pathname === "/api/admin/login") return await adminLogin(request, env);
      if (request.method === "POST" && url.pathname === "/api/admin/orders") return await adminOrders(request, env);
      return Response.json({ error: "Маршрут не найден." }, { status: 404 });
    } catch (error) {
      console.error("HydroMarket API", url.pathname, error?.stack || error);
      return Response.json({ error: "Внутренняя ошибка. Повторите попытку позже." }, { status: 500 });
    }
  }
};
