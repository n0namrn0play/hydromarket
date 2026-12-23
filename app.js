// Каталог, личный кабинет и оформление заказов.
const grid = document.getElementById("productGrid");
const searchInput = document.getElementById("searchInput");
const currency = new Intl.NumberFormat("ru-RU");
const icons = {
  "Гидравлические тележки": "🛒",
  "Ножничные тележки": "⬆️",
  "Весовые тележки": "⚖️",
  "Запчасти": "⚙️"
};
let products = [];
let activeCategory = "Все товары";
let cart = readCart();
let toastTimer;
let accountType = "person";

function readCart() {
  try { return JSON.parse(localStorage.getItem("hydro-cart") || "[]"); }
  catch { return []; }
}
function saveCart() {
  try { localStorage.setItem("hydro-cart", JSON.stringify(cart)); }
  catch { showToast("Не удалось сохранить корзину на этом устройстве"); }
}
function money(value) { return currency.format(Number(value) || 0) + " ₽"; }
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;",
    [String.fromCharCode(34)]: "&quot;", "'": "&#39;"
  }[char]));
}
function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2800);
}

async function loadProducts() {
  grid.innerHTML = '<div class="loading"><span class="spinner"></span> Загружаем каталог…</div>';
  const params = new URLSearchParams();
  if (activeCategory !== "Все товары") params.set("category", activeCategory);
  if (searchInput.value.trim()) params.set("q", searchInput.value.trim());
  try {
    const response = await fetch("/api/catalog?" + params.toString());
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Каталог временно недоступен");
    products = Array.isArray(data.products) ? data.products : [];
    renderProducts();
    document.getElementById("resultsLabel").textContent = products.length + " позиций";
  } catch (error) {
    grid.innerHTML = '<div class="empty-state"><strong>Не удалось загрузить каталог</strong><span>' +
      escapeHtml(error.message) + '</span><button class="filter-chip" id="retryLoad">Повторить</button></div>';
    document.getElementById("retryLoad").onclick = loadProducts;
  }
}
function renderProducts() {
  if (!products.length) {
    grid.innerHTML = '<div class="empty-state"><strong>Товаров не найдено</strong><span>Измените запрос или категорию</span></div>';
    return;
  }
  grid.innerHTML = products.map((product) => {
    const icon = icons[product.category] || "🛒";
    const image = product.image
      ? '<img loading="lazy" src="' + escapeHtml(product.image) + '" alt="' + escapeHtml(product.name) + '" onerror="this.remove()">'
      : '<span class="product-glyph">' + icon + '</span>';
    const badge = product.badge ? '<span class="product-badge">' + escapeHtml(product.badge) + '</span>' : "";
    return '<article class="product-card"><div class="product-visual">' + image + badge +
      '</div><div class="product-info"><div class="product-category">' + escapeHtml(product.category) +
      '</div><div class="product-name">' + escapeHtml(product.name) +
      '</div><div class="product-desc">' + escapeHtml(product.description || "Надёжная техника для склада") +
      '</div><div class="product-meta"><span class="price">' + money(product.price) +
      '</span><span class="stock">● В наличии</span></div><div class="product-actions">' +
      '<button class="add-button" data-add="' + escapeHtml(product.id) + '">В корзину</button>' +
      '<button class="details-button" data-details="' + escapeHtml(product.id) + '" aria-label="Подробнее">↗</button></div></div></article>';
  }).join("");
  grid.querySelectorAll("[data-add]").forEach((button) => {
    button.onclick = () => addToCart(button.dataset.add);
  });
  grid.querySelectorAll("[data-details]").forEach((button) => {
    button.onclick = () => showDetails(button.dataset.details);
  });
}
function addToCart(id) {
  const product = products.find((item) => item.id === id);
  if (!product) return;
  const inCart = cart.find((item) => item.id === id);
  if (inCart) inCart.quantity = Math.min(20, inCart.quantity + 1);
  else cart.push({ id, name: product.name, price: Number(product.price), category: product.category, quantity: 1 });
  saveCart();
  renderCart();
  showToast("Товар добавлен в корзину");
}
function changeQuantity(id, change) {
  const item = cart.find((row) => row.id === id);
  if (!item) return;
  item.quantity += change;
  if (item.quantity < 1) cart = cart.filter((row) => row.id !== id);
  if (item.quantity > 20) item.quantity = 20;
  saveCart();
  renderCart();
}
function renderCart() {
  const count = cart.reduce((sum, item) => sum + item.quantity, 0);
  document.getElementById("cartCount").textContent = count;
  document.getElementById("drawerCount").textContent = count ? "(" + count + ")" : "";
  const list = document.getElementById("cartItems");
  const bottom = document.getElementById("cartBottom");
  if (!cart.length) {
    list.innerHTML = '<div class="cart-empty">Корзина пока пуста.<br>Добавьте подходящую тележку.</div>';
    bottom.innerHTML = "";
    return;
  }
  list.innerHTML = cart.map((item) => '<div class="cart-row"><div class="cart-thumb">' +
    (icons[item.category] || "🛒") + '</div><div><div class="cart-product-name">' + escapeHtml(item.name) +
    '</div><div class="cart-line-price">' + money(item.price * item.quantity) +
    '</div><div class="qty-control"><button data-qty="-1" data-id="' + escapeHtml(item.id) +
    '" aria-label="Уменьшить">−</button><span>' + item.quantity +
    '</span><button data-qty="1" data-id="' + escapeHtml(item.id) +
    '" aria-label="Увеличить">+</button></div></div><button class="remove-item" data-remove="' +
    escapeHtml(item.id) + '" aria-label="Удалить">×</button></div>').join("");
  list.querySelectorAll("[data-qty]").forEach((button) => {
    button.onclick = () => changeQuantity(button.dataset.id, Number(button.dataset.qty));
  });
  list.querySelectorAll("[data-remove]").forEach((button) => {
    button.onclick = () => {
      cart = cart.filter((item) => item.id !== button.dataset.remove);
      saveCart(); renderCart();
    };
  });
  const total = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  bottom.innerHTML = '<div class="cart-total"><span>Итого</span><span>' + money(total) +
    '</span></div><button class="text-button clear-cart" id="clearCart">Очистить корзину</button>' +
    '<button class="primary-button checkout-button" id="checkoutOpen">Оформить заказ →</button>';
  document.getElementById("checkoutOpen").onclick = openCheckout;
  document.getElementById("clearCart").onclick = () => {
    cart = []; saveCart(); renderCart(); showToast("Корзина очищена");
  };
}
function setDrawer(open) {
  document.getElementById("cartDrawer").classList.toggle("open", open);
  document.getElementById("drawerBackdrop").classList.toggle("open", open);
  document.getElementById("cartDrawer").setAttribute("aria-hidden", String(!open));
  document.body.style.overflow = open ? "hidden" : "";
}
function openCheckout() {
  setDrawer(false);
  document.getElementById("checkoutMessage").textContent = "";
  document.getElementById("checkoutDialog").showModal();
}
async function submitOrder(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector('[type="submit"]');
  const message = document.getElementById("checkoutMessage");
  button.disabled = true;
  button.textContent = "Отправляем…";
  message.textContent = "";
  try {
    const response = await fetch("/api/orders", {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({
        name: form.elements.name.value.trim(),
        phone: form.elements.phone.value.trim(),
        items: cart.map((item) => ({ id: item.id, quantity: item.quantity }))
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Не удалось оформить заказ");
    message.textContent = "Заявка №" + data.orderId + " принята. Спасибо!";
    message.classList.add("success");
    cart = []; saveCart(); renderCart(); form.reset();
    setTimeout(() => document.getElementById("checkoutDialog").close(), 2200);
  } catch (error) {
    message.textContent = error.message || "Ошибка соединения. Попробуйте снова.";
  } finally {
    button.disabled = false;
    button.textContent = "Отправить заявку";
  }
}
function renderAccountAuth(mode, type, message) {
  accountType = type;
  const content = document.getElementById("accountContent");
  const notice = message ? '<div class="form-message ' + (message.success ? "success" : "") + '">' + escapeHtml(message.text) + '</div>' : '<div class="form-message" id="accountMessage"></div>';
  const company = type === "company";
  const tabs = '<div class="account-tabs"><button type="button" data-account-mode="login" class="' + (mode === "login" ? "selected" : "") + '">Вход</button><button type="button" data-account-mode="register" class="' + (mode === "register" ? "selected" : "") + '">Регистрация</button></div>';
  if (mode === "login") {
    content.innerHTML = tabs + notice + '<form id="accountLoginForm"><label>E-mail<input name="email" type="email" autocomplete="email" required placeholder="name@example.ru"></label><label>Пароль<input name="password" type="password" autocomplete="current-password" required minlength="8" placeholder="Не менее 8 символов"></label><button class="primary-button account-submit" type="submit">Войти</button></form>';
    content.querySelector("#accountLoginForm").onsubmit = submitAccountLogin;
  } else {
    const legalFields = company ? '<label>Название организации<input name="companyName" required maxlength="160" autocomplete="organization" placeholder="ООО «Компания»"></label><div class="form-grid"><label>ИНН<input name="inn" required inputmode="numeric" maxlength="12" placeholder="10 или 12 цифр"></label><label>КПП<input name="kpp" inputmode="numeric" maxlength="9" placeholder="9 цифр, если есть"></label></div><label>Юридический адрес<input name="legalAddress" required maxlength="240" placeholder="Индекс, город, улица, дом"></label>' : "";
    content.innerHTML = tabs + '<div class="account-types"><button type="button" data-account-type="person" class="' + (company ? "" : "selected") + '">Физическое лицо</button><button type="button" data-account-type="company" class="' + (company ? "selected" : "") + '">Юридическое лицо</button></div>' + notice + '<form id="accountRegisterForm"><label>' + (company ? "ФИО контактного лица" : "ФИО") + '<input name="fullName" required maxlength="120" autocomplete="name" placeholder="Иван Иванов"></label>' + legalFields + '<div class="form-grid"><label>Телефон<input name="phone" type="tel" required maxlength="30" autocomplete="tel" placeholder="+7 (___) ___-__-__"></label><label>E-mail<input name="email" type="email" required maxlength="160" autocomplete="email" placeholder="name@example.ru"></label></div><label>Пароль<input name="password" type="password" required minlength="8" autocomplete="new-password" placeholder="Не менее 8 символов"></label><label>Повторите пароль<input name="password2" type="password" required minlength="8" autocomplete="new-password" placeholder="Повторите пароль"></label><button class="primary-button account-submit" type="submit">Создать профиль</button></form>';
    content.querySelector("#accountRegisterForm").onsubmit = submitAccountRegister;
  }
  content.querySelectorAll("[data-account-mode]").forEach((button) => {
    button.onclick = () => renderAccountAuth(button.dataset.accountMode, accountType, null);
  });
  content.querySelectorAll("[data-account-type]").forEach((button) => {
    button.onclick = () => renderAccountAuth("register", button.dataset.accountType, null);
  });
}
function setAccountMessage(text, success) {
  const message = document.getElementById("accountMessage");
  if (!message) return;
  message.textContent = text;
  message.classList.toggle("success", Boolean(success));
}
async function showAccount() {
  const dialog = document.getElementById("accountDialog");
  const content = document.getElementById("accountContent");
  content.innerHTML = '<span class="spinner"></span> Загружаем профиль…';
  dialog.showModal();
  try {
    const [response, user] = await Promise.all([
      fetch("/api/account"), window.websim ? window.websim.getUser().catch(() => null) : null
    ]);
    const data = await response.json();
    if (response.ok && data.profile) {
      renderProfile(data, user);
      return;
    }
    renderAccountAuth("register", "person", response.status === 401 ? { text: data.error } : null);
  } catch (error) {
    renderAccountAuth("register", "person", { text: error.message || "Не удалось открыть профиль" });
  }
}
function renderProfile(data, user) {
  const profile = data.profile;
  const content = document.getElementById("accountContent");
  const company = profile.account_type === "company";
  const accountName = company ? profile.company_name : profile.full_name;
  const avatar = user && user.avatar_url ? '<img src="' + escapeHtml(user.avatar_url) + '" alt="">' : '<span class="profile-initial">' + escapeHtml(profile.full_name.slice(0, 1)) + '</span>';
  const identity = user && user.username && user.username !== "anonymous"
    ? '<a href="https://websim.com/@' + encodeURIComponent(user.username) + '" target="_blank" rel="noopener">@' + escapeHtml(user.username) + '</a>'
    : '<b>' + escapeHtml(profile.full_name) + '</b>';
  const contact = '<div>' + escapeHtml(profile.email) + ' · ' + escapeHtml(profile.phone) + '</div>';
  const details = company ? '<div>ИНН ' + escapeHtml(profile.inn) + (profile.kpp ? ' · КПП ' + escapeHtml(profile.kpp) : '') + '</div><div>' + escapeHtml(profile.legal_address) + '</div>' : "";
  const orders = data.orders.length ? data.orders.map((order) => '<div class="order-card"><div><b>Заказ №' + order.id + '</b><small>' + escapeHtml(new Date(order.created_at + "Z").toLocaleDateString("ru-RU")) + ' · ' + order.item_count + ' шт.</small></div><strong>' + money(order.total) + '</strong></div>').join("") : '<div class="account-empty compact">Заказов пока нет. Выберите тележку в каталоге.</div>';
  content.innerHTML = '<div class="profile-row">' + avatar + '<div>' + identity + '<small>' + escapeHtml(accountName) + '</small></div></div><div class="profile-details">' + contact + details + '</div><h3 class="orders-title">История заказов</h3>' + orders;
}
async function submitAccountRegister(event) {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  const password = String(data.get("password") || "");
  if (password !== String(data.get("password2") || "")) {
    setAccountMessage("Пароли не совпадают.");
    return;
  }
  const payload = {
    accountType, fullName: String(data.get("fullName") || "").trim(),
    email: String(data.get("email") || "").trim(), phone: String(data.get("phone") || "").trim(), password,
    companyName: String(data.get("companyName") || "").trim(), inn: String(data.get("inn") || "").trim(),
    kpp: String(data.get("kpp") || "").trim(), legalAddress: String(data.get("legalAddress") || "").trim()
  };
  try {
    const response = await fetch("/api/account/register", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(payload) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Не удалось создать профиль");
    await showAccount();
    showToast("Профиль создан");
  } catch (error) { setAccountMessage(error.message || "Ошибка регистрации"); }
}
async function submitAccountLogin(event) {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  try {
    const response = await fetch("/api/account/login", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ email: String(data.get("email") || "").trim(), password: String(data.get("password") || "") }) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Не удалось войти");
    await showAccount();
    showToast("Вход выполнен");
  } catch (error) { setAccountMessage(error.message || "Ошибка входа"); }
}
function openAccountFromCheckout() {
  document.getElementById("checkoutDialog").close();
  showAccount();
}
function openImport() {
  document.getElementById("importMessage").textContent = "";
  document.getElementById("importDialog").showModal();
}
async function submitImport(event) {
  event.preventDefault();
  const button = event.currentTarget.querySelector('[type="submit"]');
  const message = document.getElementById("importMessage");
  button.disabled = true;
  button.textContent = "Разбираем HTML…";
  message.className = "form-message";
  try {
    const response = await fetch("/api/import", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ html: document.getElementById("importHtml").value }) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Импорт не выполнен");
    message.textContent = result.imported ? "Добавлено товаров: " + result.imported : result.message;
    message.classList.toggle("success", Boolean(result.imported));
    if (result.imported) {
      document.getElementById("parserStatus").textContent = "Каталог обновлён: +" + result.imported + " товаров";
      await loadProducts();
      setTimeout(() => document.getElementById("importDialog").close(), 1800);
    }
  } catch (error) { message.textContent = error.message || "Ошибка импорта"; }
  finally { button.disabled = false; button.textContent = "Разобрать и добавить товары"; }
}
function showDetails(id) {
  const product = products.find((item) => item.id === id);
  if (!product) return;
  const icon = icons[product.category] || "🛒";
  const image = product.image ? '<img src="' + escapeHtml(product.image) + '" alt="' + escapeHtml(product.name) + '">' : icon;
  document.getElementById("detailsContent").innerHTML = '<div class="detail-visual">' + image + '</div><div class="eyebrow muted">' + escapeHtml(product.category) + '</div><h2>' + escapeHtml(product.name) + '</h2><p class="detail-description">' + escapeHtml(product.description || "Надёжная техника для склада.") + '</p><div class="detail-price">' + money(product.price) + '</div><button class="primary-button detail-add" id="detailAdd">Добавить в корзину</button>';
  document.getElementById("detailAdd").onclick = () => {
    addToCart(product.id);
    document.getElementById("detailsDialog").close();
  };
  document.getElementById("detailsDialog").showModal();
}
function chooseCategory(category) {
  activeCategory = category;
  document.querySelectorAll(".nav-item[data-category]").forEach((button) => button.classList.toggle("active", button.dataset.category === category));
  document.querySelectorAll(".filter-chip[data-category]").forEach((button) => button.classList.toggle("selected", button.dataset.category === category));
  document.getElementById("sectionTitle").textContent = category === "Все товары" ? (searchInput.value.trim() ? "Результаты поиска" : "Популярные тележки") : category;
  loadProducts();
}

// Привязка действий интерфейса.
document.getElementById("categoryNav").onclick = (event) => {
  const button = event.target.closest("[data-category]");
  if (button) chooseCategory(button.dataset.category);
};
document.getElementById("filterRow").onclick = (event) => {
  const button = event.target.closest("[data-category]");
  if (button) chooseCategory(button.dataset.category);
};
document.getElementById("searchForm").onsubmit = (event) => { event.preventDefault(); chooseCategory("Все товары"); };
["catalogBtn", "heroShop", "bottomShop"].forEach((id) => {
  document.getElementById(id).onclick = () => document.getElementById("productsSection").scrollIntoView({ behavior: "smooth" });
});
document.getElementById("accountOpen").onclick = showAccount;
document.getElementById("importOpen").onclick = openImport;
document.getElementById("cartOpen").onclick = () => setDrawer(true);
document.getElementById("cartClose").onclick = () => setDrawer(false);
document.getElementById("drawerBackdrop").onclick = () => setDrawer(false);
document.getElementById("checkoutAccount").onclick = openAccountFromCheckout;
document.querySelectorAll("[data-close]").forEach((button) => {
  button.onclick = () => document.getElementById(button.dataset.close).close();
});
document.getElementById("checkoutForm").onsubmit = submitOrder;
document.getElementById("importForm").onsubmit = submitImport;
document.addEventListener("keydown", (event) => { if (event.key === "Escape") setDrawer(false); });
renderCart();
loadProducts();
window.websim?.screenshotReady();
