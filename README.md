# Clock It: grocery website with a market basket recommender

A small grocery website that recommends products with **Market Basket Analysis**.
The **Apriori** algorithm is written from scratch in `market_basket.py`. It mines association
rules such as *{Spaghetti, Pasta Sauce} → Parmesan* from past shopping baskets, and the shop
uses those rules to suggest items for the customer's current basket.

## Run it

```powershell
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000. On first start the app creates `basket_data/transactions.csv`
(4,000 synthetic baskets). To rebuild that data, run `python generate_transactions.py`.

## Files

| File | What it does |
|---|---|
| `catalog.py` | 53 products (name, category, price in ₹, emoji), including cold drinks and Buldak ramen |
| `generate_transactions.py` | Creates realistic synthetic baskets with built-in buying patterns (breakfast, pasta night, tacos…) plus random impulse buys |
| `market_basket.py` | Apriori, association rules (support, confidence, lift) and the `BasketRecommender` class. Run it on its own to print the top rules. |
| `app.py` | Flask backend: REST API + serves the website |
| `templates/index.html`, `static/` | Frontend (HTML, CSS, vanilla JavaScript) |

## How the recommendation works

1. **Frequent itemsets**: Apriori finds every group of products that appears in at least 1% of baskets (min support).
2. **Rules**: each frequent itemset is split into *A → B*. A rule is kept if confidence ≥ 20% and lift > 1.
   - support = share of baskets containing A and B
   - confidence = P(B | A)
   - lift = confidence / support(B). Above 1 means A and B are bought together more often than by chance.
3. **Recommend**: for the current basket, every rule whose left side is already in the basket votes for its
   right-side items with score `confidence × lift`. The best-scoring items are shown, each with
   "Because you have …". An empty basket (cold start) shows the best sellers.
4. **Learn from orders**: checkout appends the basket to `transactions.csv` and retrains the model.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/products?category=&q=` | Catalog and categories |
| GET | `/api/products/<id>/related` | Frequently bought together |
| POST | `/api/recommend` body `{"cart": ["pasta"]}` | Recommendations for a basket |
| GET | `/api/rules?limit=25&sort=lift` | Top rules (sort: lift, confidence or support) |
| GET | `/api/stats` | Dataset and model summary, best sellers |
| POST | `/api/checkout` body `{"cart": [...]}` | Save the order and retrain |

## Website features

- Product grid with category filter and search
- Basket with quantities and total (kept in localStorage)
- Live "Recommended for your basket" panel showing confidence and lift
- Click a product image to see "Frequently bought together"
- **Basket insights** tab: dataset stats, top rules table (sortable), best sellers
