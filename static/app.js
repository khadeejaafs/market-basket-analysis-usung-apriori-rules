// Clock It frontend: talks to the Flask API and renders shop, cart, recommendations and insights.

const state = {
  products: [],
  byId: {},
  category: "All",
  query: "",
  cart: JSON.parse(localStorage.getItem("freshcart-cart") || "{}"), // { productId: qty }
};

const $ = (sel) => document.querySelector(sel);
const money = (n) => `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
const pct = (n) => `${Math.round(n * 100)}%`;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, options = {}) {
  let res;
  try {
    res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new Error("Can't reach the server. Start it with: python app.py");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error || `Server error (${res.status})`);
  }
  return res.json();
}

// any failed request that nobody handled: tell the user instead of failing silently
window.addEventListener("unhandledrejection", (e) => toast(e.reason?.message || "Something went wrong"));

/* ---------------- catalog ---------------- */
async function loadProducts() {
  const data = await api("/api/products");
  state.products = data.products;
  state.products.forEach((p) => (state.byId[p.id] = p));
  renderCategories(["All", ...data.categories]);
  renderProducts();
}

function renderCategories(categories) {
  $("#categories").innerHTML = categories
    .map((c) => `<button class="chip ${c === state.category ? "active" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`)
    .join("");
}

function renderProducts() {
  const q = state.query.toLowerCase();
  const list = state.products.filter(
    (p) =>
      (state.category === "All" || p.category === state.category) &&
      (!q || p.name.toLowerCase().includes(q) || p.category.toLowerCase().includes(q))
  );
  $("#products").innerHTML = list.length
    ? list.map(productCard).join("")
    : `<p class="muted">No products match “${esc(state.query)}”.</p>`;
}

function productCard(p) {
  const inCart = state.cart[p.id];
  return `
    <div class="card">
      <div class="thumb" data-open="${p.id}" title="See what goes with it">${p.emoji}</div>
      <div class="cat">${esc(p.category)}</div>
      <div class="name">${esc(p.name)}</div>
      <div class="row">
        <span class="price">${money(p.price)}</span>
        <button class="add ${inCart ? "in-cart" : ""}" data-add="${p.id}">${inCart ? `In basket (${inCart})` : "Add"}</button>
      </div>
    </div>`;
}

/* ---------------- cart ---------------- */
function saveCart() {
  localStorage.setItem("freshcart-cart", JSON.stringify(state.cart));
}

function addToCart(id, delta = 1) {
  const qty = (state.cart[id] || 0) + delta;
  if (qty <= 0) delete state.cart[id];
  else state.cart[id] = qty;
  saveCart();
  renderCart();
  renderProducts();
  loadRecommendations();
}

function renderCart() {
  const ids = Object.keys(state.cart).filter((id) => state.byId[id]);
  const count = ids.reduce((n, id) => n + state.cart[id], 0);
  const total = ids.reduce((s, id) => s + state.byId[id].price * state.cart[id], 0);
  $("#cart-count").textContent = count;
  $("#cart-total").textContent = money(total);
  $("#checkout").disabled = ids.length === 0;
  $("#cart-empty").classList.toggle("hidden", ids.length > 0);
  $("#cart-items").innerHTML = ids
    .map((id) => {
      const p = state.byId[id];
      return `
      <li>
        <span class="emoji">${p.emoji}</span>
        <div class="info">${esc(p.name)}<br><span class="muted small">${money(p.price * state.cart[id])}</span></div>
        <div class="qty">
          <button data-dec="${id}" aria-label="Remove one">−</button>
          <span>${state.cart[id]}</span>
          <button data-add="${id}" aria-label="Add one">+</button>
        </div>
      </li>`;
    })
    .join("");
}

/* ---------------- recommendations ---------------- */
let recRequest = 0;
async function loadRecommendations() {
  const myRequest = ++recRequest;
  const data = await api("/api/recommend", {
    method: "POST",
    body: JSON.stringify({ cart: Object.keys(state.cart) }),
  });
  if (myRequest !== recRequest) return; // a newer request already answered
  $("#recs").innerHTML = data.recommendations.map(recCard).join("");
}

function recCard(r) {
  const p = r.product;
  let why, badges;
  if (r.source === "rule") {
    why = `Because you have ${r.because.map((b) => esc(b.name)).join(" + ")}`;
    badges = `<span class="badge">${pct(r.confidence)} confidence</span><span class="badge lift">lift ${r.lift}×</span>`;
  } else {
    why = "Popular with other shoppers";
    badges = `<span class="badge pop">in ${pct(r.support)} of baskets</span>`;
  }
  return `
    <div class="rec">
      <span class="emoji">${p.emoji}</span>
      <div class="info">
        <div class="title">${esc(p.name)} · ${money(p.price)}</div>
        <div class="why">${why}</div>
        <div class="badges">${badges}</div>
      </div>
      <button class="add" data-add="${p.id}">Add</button>
    </div>`;
}

/* ---------------- product modal ---------------- */
async function openProduct(id) {
  const data = await api(`/api/products/${encodeURIComponent(id)}/related`);
  const p = data.product;
  const related = data.related.filter((r) => r.source === "rule");
  $("#modal-body").innerHTML = `
    <div class="modal-hero">
      <div class="thumb">${p.emoji}</div>
      <div>
        <div class="muted small">${esc(p.category)}</div>
        <h2 style="margin:2px 0">${esc(p.name)}</h2>
        <div class="price">${money(p.price)}</div>
      </div>
    </div>
    <button class="primary" style="margin-top:14px" data-add="${p.id}">Add to basket</button>
    <h3>Frequently bought together</h3>
    ${related.length ? related.map(recCard).join("") : `<p class="muted">No strong associations for this item yet.</p>`}`;
  $("#modal").classList.remove("hidden");
}

/* ---------------- checkout ---------------- */
async function checkout() {
  const btn = $("#checkout");
  const cart = Object.entries(state.cart).flatMap(([id, qty]) => Array(qty).fill(id));
  btn.disabled = true;
  btn.textContent = "Placing order…";
  let order;
  try {
    order = await api("/api/checkout", { method: "POST", body: JSON.stringify({ cart }) });
  } finally {
    btn.textContent = "Checkout";
    btn.disabled = Object.keys(state.cart).length === 0;
  }
  state.cart = {};
  saveCart();
  renderCart();
  renderProducts();
  loadRecommendations();
  toast(`Order ${order.order_id} placed: ${order.items} items, ${money(order.total)}. Model retrained on ${order.transactions} baskets.`);
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.add("hidden"), 4000);
}

/* ---------------- insights ---------------- */
async function loadInsights() {
  const [stats, rules] = await Promise.all([
    api("/api/stats"),
    api(`/api/rules?limit=25&sort=${$("#rule-sort").value}`),
  ]);
  $("#stats").innerHTML = [
    ["Transactions analysed", stats.transactions.toLocaleString()],
    ["Average basket size", stats.avg_basket_size],
    ["Frequent itemsets", stats.frequent_itemsets],
    ["Association rules", stats.rules],
    ["Min support / confidence", `${pct(stats.min_support)} / ${pct(stats.min_confidence)}`],
  ]
    .map(([label, value]) => `<div class="stat"><div class="label">${label}</div><div class="value">${value}</div></div>`)
    .join("");

  const pills = (items) => items.map((p) => `<span class="pill">${p.emoji} ${esc(p.name)}</span>`).join("");
  const maxLift = Math.max(...rules.rules.map((r) => r.lift), 1);
  $("#rules-body").innerHTML = rules.rules
    .map(
      (r) => `
      <tr>
        <td>${pills(r.antecedent)}</td>
        <td>→</td>
        <td>${pills(r.consequent)}</td>
        <td class="num">${pct(r.support)}</td>
        <td class="num">${pct(r.confidence)}</td>
        <td class="num">${r.lift}×<div class="bar"><span style="width:${(r.lift / maxLift) * 100}%"></span></div></td>
      </tr>`
    )
    .join("");

  const maxSup = stats.best_sellers[0]?.support || 1;
  $("#best-sellers").innerHTML = stats.best_sellers
    .map(
      (b) => `
      <div class="seller">
        <span class="emoji">${b.product.emoji}</span>
        <div class="info">${esc(b.product.name)} <span class="muted small">· ${pct(b.support)} of baskets</span>
          <div class="bar"><span style="width:${(b.support / maxSup) * 100}%"></span></div>
        </div>
      </div>`
    )
    .join("");
}

function showView(view) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.view === view));
  $("#view-shop").classList.toggle("hidden", view !== "shop");
  $("#view-insights").classList.toggle("hidden", view !== "insights");
  if (view === "insights") loadInsights();
}

/* ---------------- events ---------------- */
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-add],[data-dec],[data-open],[data-cat],.tab,.modal-close");
  if (!t) {
    if (e.target.id === "modal") $("#modal").classList.add("hidden");
    return;
  }
  if (t.dataset.add) addToCart(t.dataset.add, 1);
  else if (t.dataset.dec) addToCart(t.dataset.dec, -1);
  else if (t.dataset.open) openProduct(t.dataset.open);
  else if (t.dataset.cat) {
    state.category = t.dataset.cat;
    document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c.dataset.cat === state.category));
    renderProducts();
  } else if (t.classList.contains("tab")) showView(t.dataset.view);
  else if (t.classList.contains("modal-close")) $("#modal").classList.add("hidden");
});

$("#search").addEventListener("input", (e) => {
  state.query = e.target.value.trim();
  showView("shop");
  renderProducts();
});
$("#checkout").addEventListener("click", () => checkout().catch((err) => toast(err.message)));
$("#rule-sort").addEventListener("change", loadInsights);
$("#cart-toggle").addEventListener("click", () => {
  showView("shop");
  $("#cart").scrollIntoView({ behavior: "smooth" });
});
document.addEventListener("keydown", (e) => e.key === "Escape" && $("#modal").classList.add("hidden"));

(async function init() {
  await loadProducts();
  renderCart();
  loadRecommendations();
})();
