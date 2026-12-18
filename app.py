"""Clock It: Flask backend for the grocery shop with market-basket recommendations.

Run:  python app.py   then open http://127.0.0.1:5000

API
---
GET  /api/products                    catalog (optional ?category=&q=)
GET  /api/products/<id>/related       "frequently bought together" for one product
POST /api/recommend   {"cart": [...]} recommendations for the whole cart
GET  /api/rules?limit=25&sort=lift    strongest association rules
GET  /api/stats                       dataset + model summary
POST /api/checkout    {"cart": [...]} saves the order as a new transaction and retrains
"""
import csv
import os
import threading

from flask import Flask, jsonify, render_template, request

import generate_transactions
from catalog import PRODUCT_BY_ID
from market_basket import BasketRecommender, load_transactions

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "basket_data", "transactions.csv")

app = Flask(__name__)
model_lock = threading.Lock()

if not os.path.exists(DATA_PATH):
    generate_transactions.main()

model = BasketRecommender(min_support=0.01, min_confidence=0.2).fit(load_transactions(DATA_PATH))


def product(pid):
    return PRODUCT_BY_ID.get(pid)


def enrich(recs):
    """Attach product details to recommendation dicts so the frontend can render them."""
    out = []
    for r in recs:
        p = product(r["item"])
        if p is None:
            continue
        out.append({
            **r,
            "product": p,
            "because": [product(b) for b in r["because"] if product(b)],
            "confidence": round(r["confidence"], 3) if r["confidence"] is not None else None,
            "lift": round(r["lift"], 2) if r["lift"] is not None else None,
            "support": round(r["support"], 4),
            "score": round(r["score"], 3),
        })
    return out


def valid_cart(data):
    cart = (data or {}).get("cart", [])
    if not isinstance(cart, list):
        return None
    return [pid for pid in cart if pid in PRODUCT_BY_ID]


def int_arg(name, default, upper):
    try:
        return max(1, min(int(request.args.get(name, default)), upper))
    except ValueError:
        return default


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/api/products")
def list_products():
    category = request.args.get("category", "").strip()
    q = request.args.get("q", "").strip().lower()
    items = list(PRODUCT_BY_ID.values())
    if category and category != "All":
        items = [p for p in items if p["category"] == category]
    if q:
        items = [p for p in items if q in p["name"].lower() or q in p["category"].lower()]
    categories = sorted({p["category"] for p in PRODUCT_BY_ID.values()})
    return jsonify({"products": items, "categories": categories})


@app.get("/api/products/<pid>/related")
def related(pid):
    if pid not in PRODUCT_BY_ID:
        return jsonify({"error": "unknown product"}), 404
    with model_lock:
        recs = model.frequently_bought_with(pid, top_k=4)
    return jsonify({"product": product(pid), "related": enrich(recs)})


@app.post("/api/recommend")
def recommend():
    cart = valid_cart(request.get_json(silent=True))
    if cart is None:
        return jsonify({"error": "cart must be a list of product ids"}), 400
    with model_lock:
        recs = model.recommend(cart, top_k=int_arg("k", 6, 20))
    return jsonify({"cart": cart, "recommendations": enrich(recs)})


@app.get("/api/rules")
def rules():
    sort = request.args.get("sort", "lift")
    if sort not in ("lift", "confidence", "support"):
        sort = "lift"
    with model_lock:
        ranked = sorted(model.rules, key=lambda r: r[sort], reverse=True)[:int_arg("limit", 25, 200)]
    return jsonify({"rules": [{
        "antecedent": [product(i) for i in sorted(r["antecedent"])],
        "consequent": [product(i) for i in sorted(r["consequent"])],
        "support": round(r["support"], 4),
        "confidence": round(r["confidence"], 3),
        "lift": round(r["lift"], 2),
    } for r in ranked]})


@app.get("/api/stats")
def stats():
    with model_lock:
        s = model.stats()
        top = sorted(model.popularity.items(), key=lambda x: -x[1])[:8]
    s["best_sellers"] = [{"product": product(i), "support": round(v, 3)} for i, v in top]
    return jsonify(s)


@app.post("/api/checkout")
def checkout():
    global model
    cart = valid_cart(request.get_json(silent=True))
    if not cart:
        return jsonify({"error": "cart is empty"}), 400
    with model_lock:
        new_id = len(model.transactions) + 1
        with open(DATA_PATH, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            for pid in sorted(set(cart)):
                writer.writerow([f"web-{new_id}", pid])
        # retrain so the new basket immediately shapes future recommendations
        model = BasketRecommender(model.min_support, model.min_confidence).fit(load_transactions(DATA_PATH))
    total = round(sum(PRODUCT_BY_ID[p]["price"] for p in cart), 2)
    return jsonify({"order_id": f"web-{new_id}", "items": len(cart), "total": total,
                    "transactions": len(model.transactions)})


if __name__ == "__main__":
    app.run(debug=True)
