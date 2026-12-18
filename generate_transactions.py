"""Create a synthetic history of shopping baskets for the grocery shop.

Real shops have patterns: people who buy pasta often buy pasta sauce, nachos go with salsa,
breakfast shoppers buy milk + cereal. We bake such "shopping missions" into the data, add
random noise, and the market basket analysis then has to discover the patterns on its own.

Run:  python generate_transactions.py
Out:  basket_data/transactions.csv   (columns: transaction_id, item)
"""
import csv
import os
import random

from catalog import PRODUCTS

# Shopping missions: (weight, core items always bought, optional items each with a probability)
MISSIONS = [
    (14, ["bread"], {"butter": 0.6, "jam": 0.45, "milk": 0.4, "eggs": 0.3, "peanut_butter": 0.2}),
    (12, ["milk"], {"cereal": 0.6, "banana": 0.45, "coffee": 0.25, "yogurt": 0.2}),
    (10, ["pasta"], {"tomato_sauce": 0.75, "parmesan": 0.5, "beef_mince": 0.4, "onion": 0.35, "olive_oil": 0.2, "wine": 0.2}),
    (8, ["chips"], {"salsa": 0.6, "soda": 0.55, "beer": 0.35, "popcorn": 0.2}),
    (7, ["tortilla"], {"chicken": 0.55, "avocado": 0.5, "salsa": 0.45, "cheese": 0.4, "lettuce": 0.35}),
    (7, ["eggs"], {"bacon": 0.6, "bread": 0.4, "orange_juice": 0.35, "coffee": 0.25}),
    (6, ["coffee"], {"croissant": 0.5, "milk": 0.5, "cookies": 0.25}),
    (6, ["salmon"], {"lemon": 0.6, "rice": 0.45, "lettuce": 0.3, "wine": 0.3}),
    (5, ["diapers"], {"beer": 0.45, "tissues": 0.4, "water": 0.25}),
    (5, ["bagel"], {"cream_cheese": 0.7, "salmon": 0.2, "coffee": 0.3}),
    (5, ["lettuce"], {"tomato": 0.7, "onion": 0.35, "olive_oil": 0.4, "avocado": 0.3, "chicken": 0.3}),
    (4, ["strawberry"], {"yogurt": 0.5, "chocolate": 0.25, "banana": 0.3}),
    (4, ["wine"], {"cheese": 0.6, "baguette": 0.5, "chocolate": 0.3}),
    (3, ["tea"], {"cookies": 0.5, "milk": 0.4, "lemon": 0.25}),
    (3, ["detergent"], {"tissues": 0.5, "water": 0.3}),
    # spicy ramen night
    (6, ["buldak"], {"eggs": 0.45, "cheese": 0.4, "cream_cheese": 0.45, "diet_coke": 0.35, "thums_up": 0.25, "buldak_carbonara": 0.3}),
    (4, ["buldak_carbonara"], {"cheese": 0.5, "cream_cheese": 0.4, "eggs": 0.35, "diet_coke": 0.3, "sprite": 0.2}),
    # cold drinks
    (6, ["diet_coke"], {"popcorn": 0.45, "chips": 0.4, "salsa": 0.25, "sprite": 0.3}),
    (5, ["thums_up"], {"chips": 0.55, "popcorn": 0.3, "sprite": 0.3, "fanta": 0.25}),
    (4, ["fanta"], {"cookies": 0.45, "popcorn": 0.35, "chocolate": 0.3}),
    (4, ["red_bull"], {"chocolate": 0.45, "chips": 0.35, "water": 0.3, "coffee": 0.2}),
]

ALL_IDS = [p[0] for p in PRODUCTS]


def make_basket(rng):
    basket = set()
    # a shopper does 1 or 2 missions per trip
    n_missions = 1 if rng.random() < 0.7 else 2
    weights = [m[0] for m in MISSIONS]
    for _, core, optional in rng.choices(MISSIONS, weights=weights, k=n_missions):
        basket.update(core)
        for item, prob in optional.items():
            if rng.random() < prob:
                basket.add(item)
    # impulse buys / noise
    for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
        basket.add(rng.choice(ALL_IDS))
    return basket


def main(n_transactions=4000, seed=42):
    rng = random.Random(seed)
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "basket_data")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "transactions.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["transaction_id", "item"])
        for tid in range(1, n_transactions + 1):
            for item in sorted(make_basket(rng)):
                writer.writerow([tid, item])
    print(f"Wrote {n_transactions} transactions to {path}")
    return path


if __name__ == "__main__":
    main()
