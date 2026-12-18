# 🥕 Clock It: a grocery shop that knows what goes in your basket

**Clock It** is a grocery shopping website with a built-in **recommender system**.
It uses **Market Basket Analysis** and the **Apriori algorithm** to learn which products people
buy together. It then suggests those products while you shop, the way real online stores show
"Frequently bought together".

Put **Buldak ramen** in your basket and Clock It suggests **cream cheese, cheddar and eggs**.
Add **spaghetti** and it suggests **pasta sauce and parmesan**. Every suggestion comes from
rules mined from past shopping baskets, and the site shows the numbers behind each one.

Tech stack: **Python · Flask · HTML · CSS · JavaScript**. Apriori is written **from scratch**, with
no machine learning library, so every step can be read and explained.

---

## Contents

1. [Features](#1-features)
2. [Quick start](#2-quick-start)
3. [Project structure](#3-project-structure)
4. [What is Market Basket Analysis?](#4-what-is-market-basket-analysis)
5. [The three measures: support, confidence, lift](#5-the-three-measures-support-confidence-and-lift)
6. [The Apriori algorithm, step by step](#6-the-apriori-algorithm-step-by-step)
7. [A worked example by hand](#7-a-worked-example-by-hand)
8. [From itemsets to association rules](#8-from-itemsets-to-association-rules)
9. [How the recommender uses the rules](#9-how-the-recommender-uses-the-rules)
10. [The dataset](#10-the-dataset)
11. [Results on the shop data](#11-results-on-the-shop-data)
12. [System architecture](#12-system-architecture)
13. [REST API reference](#13-rest-api-reference)
14. [The website](#14-the-website)
15. [Settings you can change](#15-settings-you-can-change)
16. [Limitations and future work](#16-limitations-and-future-work)
17. [Viva / interview questions](#17-viva--interview-questions)

---

## 1. Features

| Feature | What it does |
|---|---|
| 🛒 **Shop** | 53 grocery products in 8 categories, priced in rupees (₹), with search and category filters |
| ✨ **Basket recommendations** | As you add items, the cart suggests what usually goes with them, and says why: *"Because you have Spaghetti + Tomato Pasta Sauce · 50% confidence · lift 7.43×"* |
| 🔗 **Frequently bought together** | Click any product image to see the items most often bought with it |
| 📊 **Basket insights** | A dashboard with the strongest rules (sortable by lift, confidence or support), dataset statistics and best sellers |
| 🔁 **Learns from orders** | Each checkout is saved as a new transaction and the model is retrained straight away |
| 🆕 **Cold start** | An empty basket shows the best sellers, so there's always something to suggest |

---

## 2. Quick start

You need **Python 3.10 or newer**.

```powershell
# 1. get the code
git clone https://github.com/khadeejaafs/market-basket-analysis-usung-apriori-rules.git
cd market-basket-analysis-usung-apriori-rules

# 2. install Flask (the only dependency)
pip install -r requirements.txt

# 3. start the website
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

- On the first run the app creates `basket_data/transactions.csv` with 4,000 shopping baskets
  and trains the model, which takes about a second.
- Keep the terminal open: closing it (or pressing **Ctrl + C**) stops the website.
- To see the mined rules in the terminal without the website, run `python market_basket.py`.
- To rebuild the shopping data from scratch, run `python generate_transactions.py`.

---

## 3. Project structure

```
market-basket-analysis/
├── app.py                     # Flask backend: REST API + serves the website
├── market_basket.py           # Apriori, association rules and the recommender (the "brain")
├── catalog.py                 # The 53 products: id, name, category, price (₹), emoji
├── generate_transactions.py   # Builds the synthetic shopping history
├── requirements.txt           # Python dependencies (just Flask)
├── templates/
│   └── index.html             # Page layout: shop, cart, insights, product popup
├── static/
│   ├── app.js                 # Frontend logic: calls the API, renders everything
│   └── style.css              # Styling
└── basket_data/               # Created on first run (not in git)
    └── transactions.csv       # One row per (basket, item)
```

---

## 4. What is Market Basket Analysis?

**Market Basket Analysis (MBA)** is a data mining technique that finds products that are
**bought together more often than chance would explain**. Its input is a list of
**transactions** (shopping baskets), and its output is a set of **association rules**:

> **{Spaghetti, Tomato Pasta Sauce} → {Parmesan}**
> *"Customers who buy spaghetti and pasta sauce often also buy parmesan."*

A rule has two sides:

- **Antecedent** (left side, "if"): the items already in the basket.
- **Consequent** (right side, "then"): the items that tend to come with them.

Real-world uses:
- **Recommendations**: "Frequently bought together" on Amazon, Flipkart, Blinkit
- **Store layout**: putting related products near each other
- **Combo offers**: "Buy ramen + cream cheese, get 10% off"
- **Stock planning**: when ramen sells out, cream cheese sales drop too

The classic (possibly legendary) example is **diapers and beer**: young parents sent out for
diapers also pick up beer. Clock It's data has this pattern too:
**{Beer, Tissues} → {Diapers}** with a lift of **11.4×**.

---

## 5. The three measures: support, confidence and lift

Say a shop has **N** baskets, and **A** and **B** are sets of items.

### Support: how common is it?

$$\text{support}(A) = \frac{\text{number of baskets containing } A}{N}$$

Support says what share of all baskets contain an itemset. Low support means the itemset is
too rare to trust.

### Confidence: how reliable is the rule?

$$\text{confidence}(A \rightarrow B) = \frac{\text{support}(A \cup B)}{\text{support}(A)} = P(B \mid A)$$

Of the baskets that contain A, the share that also contain B. It's the probability of buying B,
given that A is already in the basket.

### Lift: is it a real connection or just chance?

$$\text{lift}(A \rightarrow B) = \frac{\text{confidence}(A \rightarrow B)}{\text{support}(B)} = \frac{P(A \cap B)}{P(A)\,P(B)}$$

Confidence alone can mislead. Milk is in **23%** of all baskets, so almost *anything → milk*
gets decent confidence just because milk is popular. Lift corrects for that by comparing the
rule with how often B is bought anyway:

| Lift | Meaning |
|---|---|
| **> 1** | A and B are bought together **more** than chance: a real association ✅ |
| **= 1** | A and B are independent: knowing A tells you nothing about B |
| **< 1** | A and B are bought together **less** than chance (substitutes, like two brands of cola) |

### Example with real numbers from the shop

Out of **4,000** baskets:
- **Spaghetti** appears in **498** baskets
- **Tomato Pasta Sauce** appears in **394** baskets
- **Both** appear in **320** baskets

| Measure | Calculation | Result | In words |
|---|---|---|---|
| Support | 320 / 4000 | **8.0%** | 8% of all baskets have spaghetti and sauce together |
| Confidence | 320 / 498 | **64.3%** | 64% of spaghetti buyers also take pasta sauce |
| Lift | 0.643 / (394 / 4000) | **6.52×** | Spaghetti buyers are 6.5 times more likely than average to buy pasta sauce |

---

## 6. The Apriori algorithm, step by step

### The problem

With 53 products there are 2⁵³ ≈ **9 quadrillion** possible itemsets. Counting all of them is
impossible, so we need a way to skip most of them.

### The Apriori principle

> **If an itemset is infrequent, every bigger itemset containing it is infrequent too.**

If {Salmon, Popcorn} appears in only 0.2% of baskets, then {Salmon, Popcorn, Wine} can appear in
at most 0.2%, because every basket containing all three also contains the pair. Support can
only fall as an itemset grows (the **anti-monotone** property).

So Apriori builds itemsets **level by level**, and only from pieces that are already known to be
frequent.

### The algorithm

```
1.  Count every single item.
    Keep the items with support ≥ min_support        → L1 (frequent 1-itemsets)

2.  k = 2
3.  repeat while L(k-1) is not empty:
      a. JOIN:  merge pairs of itemsets from L(k-1) into candidates of size k
      b. PRUNE: drop a candidate if any of its (k-1)-subsets is not in L(k-1)
      c. COUNT: scan all baskets and count each surviving candidate
      d. FILTER: keep candidates with support ≥ min_support  → Lk
      e. k = k + 1

4.  All frequent itemsets = L1 ∪ L2 ∪ L3 ∪ ...
```

In this project's code (`market_basket.py`, function `apriori`):

```python
# 1) join: merge two (k-1)-itemsets into a k-itemset
# 2) prune: drop it if any of its (k-1)-subsets is not frequent
for a, b in itertools.combinations(level, 2):
    union = a | b
    if len(union) == k and union not in candidates:
        if all(frozenset(s) in prev for s in itertools.combinations(union, k - 1)):
            candidates.add(union)

# 3) count: how many baskets contain each candidate
for basket in transactions:
    for c in candidates:
        if c <= basket:          # is the candidate a subset of this basket?
            cand_counts[c] += 1
```

Each basket is stored as a Python `frozenset`, so "does this basket contain the itemset?" is a
fast subset check (`c <= basket`).

---

## 7. A worked example by hand

Five baskets, **min_support = 40%** (an itemset must appear in at least 2 of the 5 baskets):

| Basket | Items |
|---|---|
| T1 | Bread, Butter, Milk |
| T2 | Bread, Butter |
| T3 | Bread, Jam |
| T4 | Milk, Cereal |
| T5 | Bread, Butter, Jam |

**Level 1: count single items**

| Item | Count | Support | Keep? |
|---|---|---|---|
| Bread | 4 | 80% | ✅ |
| Butter | 3 | 60% | ✅ |
| Milk | 2 | 40% | ✅ |
| Jam | 2 | 40% | ✅ |
| Cereal | 1 | 20% | ❌ too rare |

**Level 2: join the survivors into pairs and count them**

| Pair | Baskets | Support | Keep? |
|---|---|---|---|
| {Bread, Butter} | T1, T2, T5 | 60% | ✅ |
| {Bread, Jam} | T3, T5 | 40% | ✅ |
| {Bread, Milk} | T1 | 20% | ❌ |
| {Butter, Milk} | T1 | 20% | ❌ |
| {Butter, Jam} | T5 | 20% | ❌ |
| {Milk, Jam} | none | 0% | ❌ |

No pair with Cereal was even built, because Cereal was already rejected. That's the Apriori
principle saving work.

**Level 3: try triples**

Joining {Bread, Butter} and {Bread, Jam} gives the candidate {Bread, Butter, Jam}. Its subset
{Butter, Jam} was **not** frequent, so it's **pruned without scanning a single basket**.
There are no candidates left, so the algorithm stops.

**Rules from the frequent pairs**

| Rule | Confidence | Lift |
|---|---|---|
| Bread → Butter | 3/4 = 75% | 0.75 / 0.60 = 1.25 |
| Butter → Bread | 3/3 = 100% | 1.00 / 0.80 = 1.25 |
| Bread → Jam | 2/4 = 50% | 0.50 / 0.40 = 1.25 |
| Jam → Bread | 2/2 = 100% | 1.00 / 0.80 = 1.25 |

So a customer with **butter** in their basket gets **bread** recommended (100% confidence).

---

## 8. From itemsets to association rules

Each frequent itemset with 2 or more items is split every possible way into
**antecedent → consequent**. For {Pasta, Sauce, Parmesan} that gives six rules:

```
{Pasta} → {Sauce, Parmesan}        {Sauce, Parmesan} → {Pasta}
{Sauce} → {Pasta, Parmesan}        {Pasta, Parmesan} → {Sauce}
{Parmesan} → {Pasta, Sauce}        {Pasta, Sauce} → {Parmesan}
```

Confidence and lift come straight from supports already counted, so no new scan of the data
is needed. A rule is **kept** only if:

- **confidence ≥ 20%** (`min_confidence`): it's reliable enough
- **lift > 1** (`min_lift`): it's a real positive association, not chance

Rules are then sorted by lift (strongest first).

---

## 9. How the recommender uses the rules

`BasketRecommender.recommend(cart)` in `market_basket.py`:

1. Look at every rule whose **antecedent is fully inside the cart**.
2. Each such rule votes for its consequent items that aren't in the cart yet, with
   **score = confidence × lift**.
3. Each item keeps its **best** score, along with the rule that gave it (shown as "Because you
   have…").
4. Return the top 6 items.
5. **Cold start:** if there are fewer than 6, fill up with the **best sellers** (highest
   support), marked "Popular with other shoppers".

Why **confidence × lift**? Confidence alone favours popular items like milk. Lift alone
favours rare, odd pairs. Multiplying them rewards items that are both **likely** and
**specific** to this basket.

Rules with **bigger antecedents** match automatically when the cart holds several items, so the
suggestions get more specific as the basket grows:

| Cart | Top suggestion | Because of the rule |
|---|---|---|
| Spaghetti | Tomato Pasta Sauce | {Spaghetti} → {Sauce}: 64% conf, lift 6.5× |
| Spaghetti + Sauce | Parmesan | {Spaghetti, Sauce} → {Parmesan}: 50% conf, lift 7.4× |
| Buldak + Diet Coke | Eggs, Cream Cheese, Cheddar | ramen-night rules |

**Learning from orders:** `POST /api/checkout` appends the order to `transactions.csv` as a new
basket and retrains the whole model (about 1 second), so the next customer benefits right away.

---

## 10. The dataset

Real store transaction data is private, so `generate_transactions.py` builds a **realistic
synthetic dataset**: 4,000 baskets, about 4.4 items per basket, fixed random seed (42) so
results can be reproduced.

Baskets are built from **shopping missions**, the reasons people go to a shop:

| Mission | Core item | Often added |
|---|---|---|
| Breakfast | Bread | Butter, jam, milk, eggs, peanut butter |
| Cereal morning | Milk | Corn flakes, bananas, coffee, yogurt |
| Pasta night | Spaghetti | Pasta sauce, parmesan, beef mince, onions, olive oil, wine |
| Movie night | Chips | Salsa, cola, beer, popcorn |
| Taco night | Tortillas | Chicken, avocado, salsa, cheddar, lettuce |
| Spicy ramen night 🍜 | Buldak ramen | Cream cheese, cheddar, eggs, Diet Coke, Thums Up |
| Cold drinks 🥤 | Diet Coke / Thums Up / Fanta / Red Bull | Popcorn, chips, chocolate, cookies |
| Baby run | Diapers | Beer, tissues, water |
| …and 10 more | | |

Each basket is 1 or 2 missions plus 0–3 random **impulse buys** (noise), so the patterns are
realistic but not perfect. **The algorithm never sees the mission list.** It has to discover the
patterns from the baskets alone, which is a good test that Apriori works.

File format (`basket_data/transactions.csv`), one row per item:

```csv
transaction_id,item
1,bread
1,butter
1,jam
2,buldak
2,cream_cheese
...
```

---

## 11. Results on the shop data

With `min_support = 1%` and `min_confidence = 20%`:

| | |
|---|---|
| Transactions | 4,000 |
| Average basket size | 4.45 items |
| Frequent itemsets | 350 (53 singles, 204 pairs, 84 triples, 9 of size 4) |
| Association rules | 602 |
| Training time | about 1 second |

Some rules it discovered:

| Rule | Confidence | Lift |
|---|---|---|
| {Spaghetti, Tomato Sauce} → {Parmesan} | 50% | 7.43× |
| {Spaghetti} → {Tomato Sauce} | 64% | 6.52× |
| {Bread} → {Butter} | 49% | 4.40× |
| {Buldak} → {Cream Cheese} | 35% | 3.69× |
| {Milk} → {Corn Flakes} | 31% | 3.61× |
| {Diet Coke} → {Popcorn} | 27% | 3.13× |
| {Beer, Tissues} → {Diapers} | 91% | 11.42× |

The strongest rules match the hidden shopping missions, so Apriori found the real structure in
the data. Exact numbers change slightly as new orders come in.

---

## 12. System architecture

```mermaid
flowchart LR
    U[Shopper's browser<br/>HTML · CSS · JS] -- fetch JSON --> F[Flask backend<br/>app.py]
    F --> R[BasketRecommender<br/>market_basket.py]
    R --> A[Apriori<br/>frequent itemsets]
    A --> AR[Association rules<br/>support · confidence · lift]
    F -- checkout appends --> D[(transactions.csv)]
    D -- load + retrain --> R
    C[catalog.py<br/>53 products] --> F
```

- The **frontend** is a single page. It never calculates recommendations itself; it asks the
  API and displays the result.
- The **backend** keeps one trained model in memory. A thread lock keeps requests safe while a
  checkout is retraining it.
- The **model** is trained once at startup and again after every checkout.

---

## 13. REST API reference

All endpoints return JSON.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/products?category=Dairy&q=cheese` | Product catalog, optionally filtered |
| `GET` | `/api/products/<id>/related` | Frequently bought together for one product |
| `POST` | `/api/recommend?k=6` | Recommendations for a whole basket |
| `GET` | `/api/rules?limit=25&sort=lift` | Top rules; `sort` = `lift`, `confidence` or `support` |
| `GET` | `/api/stats` | Dataset/model statistics and best sellers |
| `POST` | `/api/checkout` | Place an order: saves the basket and retrains |

**Example: recommendations for a basket**

```http
POST /api/recommend
Content-Type: application/json

{ "cart": ["pasta", "tomato_sauce"] }
```

```json
{
  "cart": ["pasta", "tomato_sauce"],
  "recommendations": [
    {
      "item": "parmesan",
      "product": { "id": "parmesan", "name": "Parmesan", "category": "Dairy", "price": 450, "emoji": "🧀" },
      "because": [ { "name": "Spaghetti 500g" }, { "name": "Tomato Pasta Sauce" } ],
      "confidence": 0.5,
      "lift": 7.43,
      "support": 0.04,
      "score": 3.72,
      "source": "rule"
    }
  ]
}
```

`source` is `"rule"` for a rule-based suggestion and `"popular"` for a best-seller fallback.

**Example: checkout**

```http
POST /api/checkout
Content-Type: application/json

{ "cart": ["buldak", "cream_cheese", "diet_coke"] }
```

```json
{ "order_id": "web-4001", "items": 3, "total": 340, "transactions": 4001 }
```

Product ids that don't exist are ignored. An empty cart returns `400`.

---

## 14. The website

- **Shop tab:** category chips, live search, product cards with ₹ prices and an **Add** button.
- **Basket (right side):** quantities (+ / −), total in ₹, **Checkout**, and the live
  **✨ Recommended for your basket** panel. Each suggestion shows its confidence and lift.
- **Product popup:** click a product's picture to see what's frequently bought with it.
- **Basket insights tab:** statistics cards, the top 25 rules with a lift bar (sortable), the
  best sellers, and a short "how to read this" guide.
- The basket is saved in the browser (`localStorage`), so it survives a page refresh.
- Checkout shows **"Placing order…"** while the model retrains. If the server isn't running,
  the page says so instead of failing silently.

---

## 15. Settings you can change

In `app.py`:

```python
model = BasketRecommender(min_support=0.01, min_confidence=0.2)
```

| Setting | Default | Lower it → | Raise it → |
|---|---|---|---|
| `min_support` | 0.01 (1%) | more itemsets and rules, slower, noisier | fewer, only very common patterns |
| `min_confidence` | 0.2 (20%) | more, weaker rules | fewer, more reliable rules |
| `min_lift` | 1.0 | (keep at 1: below it means negative association) | only strong associations |
| `max_len` (in `apriori`) | 4 | | longer itemsets, slower |

To add a product, add a line to `catalog.py`. To give it buying patterns, add a mission to
`generate_transactions.py`, then delete `basket_data/` (or run `python generate_transactions.py`)
and restart.

---

## 16. Limitations and future work

**Limitations**
- **Synthetic data:** patterns are realistic but designed; real data would be messier.
- **Apriori scans the data once per level.** That's fine for thousands of baskets, but for
  millions, **FP-Growth** is faster because it compresses the data into a tree and avoids
  candidate generation.
- **Retraining on every checkout** is simple but wouldn't scale; a real shop retrains on a schedule.
- **No user accounts:** recommendations depend on the basket, not on a customer's history.
- **Rarely bought items** (below 1% support) never get rules.

**Ideas for the future**
- 🛠️ **Admin panel:** see orders and update their status (packed → shipped → delivered)
- 👤 Customer login and "My orders"
- ⚡ FP-Growth, and a comparison of speed against Apriori
- 🧪 Measure recommendation quality on held-out baskets (precision@k, hit rate)
- 🗄️ Store orders in a database (SQLite or MySQL) instead of a CSV
- 💸 Combo discounts generated automatically from high-lift rules

---

## 17. Viva / interview questions

**Q: Why Apriori and not a machine learning model?**
Market basket data has no labels, so this is unsupervised pattern mining. Apriori's results are
easy to explain: every recommendation points to a concrete rule with clear numbers. That matters
when you have to justify a suggestion.

**Q: What is the Apriori property?**
Every subset of a frequent itemset must also be frequent. Equivalently, if an itemset is
infrequent, all its supersets are infrequent. That lets the algorithm prune candidates without
counting them.

**Q: Why do you need lift if you already have confidence?**
Confidence ignores how popular the consequent is. A rule like *X → Milk* can have high confidence
just because milk is in 23% of all baskets. Lift divides by the consequent's support, so it shows
whether the connection is real (lift > 1) or just chance.

**Q: What happens if min_support is too low?**
The number of itemsets grows explosively, training gets slow, and you get many rules based on a
handful of baskets that may just be coincidence.

**Q: Is the rule A → B the same as B → A?**
They have the **same support and the same lift**, but usually **different confidence**. For
example, Butter → Bread had 100% confidence while Bread → Butter had 75%.

**Q: How do you handle a new user with an empty basket (cold start)?**
Show the best sellers, ranked by support, until the basket has items that match a rule.

**Q: What's the time complexity?**
For each level k, counting costs about O(N × C_k), where N is the number of baskets and C_k the
number of candidates. Pruning keeps C_k small. In the worst case Apriori is exponential in the
number of items, which is why min_support matters.

**Q: Apriori vs FP-Growth?**
Both find the same frequent itemsets. Apriori generates candidates and scans the data once per
level. FP-Growth builds a compressed FP-tree in two scans and mines it without generating
candidates, so it's usually much faster on large datasets.

---

Made with 🛒 and Python.
