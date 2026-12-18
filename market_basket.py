"""Market Basket Analysis with the Apriori algorithm, written from scratch.

Key ideas
---------
support(X)        = share of all baskets that contain itemset X
confidence(A->B)  = support(A u B) / support(A)   -> "of baskets with A, how many also have B?"
lift(A->B)        = confidence(A->B) / support(B) -> >1 means A and B are bought together
                                                     more often than by pure chance

Apriori trick: if an itemset is rare, every bigger set containing it is rare too, so we only
build size-k candidates from frequent size-(k-1) itemsets.
"""
import csv
import itertools
from collections import Counter, defaultdict


def load_transactions(path):
    """Read transactions.csv into a list of baskets (each basket is a frozenset of item ids)."""
    baskets = defaultdict(set)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            baskets[row["transaction_id"]].add(row["item"])
    return [frozenset(b) for b in baskets.values()]


def apriori(transactions, min_support=0.01, max_len=4):
    """Return {itemset (frozenset): support} for every itemset with support >= min_support."""
    n = len(transactions)
    counts = Counter(item for basket in transactions for item in basket)
    frequent = {frozenset([i]): c / n for i, c in counts.items() if c / n >= min_support}
    level = list(frequent)  # frequent itemsets of the current size
    k = 2
    while level and k <= max_len:
        prev = set(level)
        # 1) join: merge two (k-1)-itemsets into a k-itemset
        # 2) prune: drop it if any of its (k-1)-subsets is not frequent
        candidates = set()
        for a, b in itertools.combinations(level, 2):
            union = a | b
            if len(union) == k and union not in candidates:
                if all(frozenset(s) in prev for s in itertools.combinations(union, k - 1)):
                    candidates.add(union)
        # 3) count: how many baskets contain each candidate
        cand_counts = Counter()
        for basket in transactions:
            if len(basket) < k:
                continue
            for c in candidates:
                if c <= basket:
                    cand_counts[c] += 1
        level = [c for c in candidates if cand_counts[c] / n >= min_support]
        frequent.update({c: cand_counts[c] / n for c in level})
        k += 1
    return frequent


def association_rules(frequent, min_confidence=0.2, min_lift=1.0):
    """Turn frequent itemsets into rules A -> B, keeping only confident, positive (lift>1) ones."""
    rules = []
    for itemset, support in frequent.items():
        if len(itemset) < 2:
            continue
        for r in range(1, len(itemset)):
            for antecedent in map(frozenset, itertools.combinations(itemset, r)):
                consequent = itemset - antecedent
                confidence = support / frequent[antecedent]
                lift = confidence / frequent[consequent]
                if confidence >= min_confidence and lift > min_lift:
                    rules.append({
                        "antecedent": antecedent,
                        "consequent": consequent,
                        "support": support,
                        "confidence": confidence,
                        "lift": lift,
                    })
    rules.sort(key=lambda r: (r["lift"], r["confidence"]), reverse=True)
    return rules


class BasketRecommender:
    """Recommend products for a shopping cart from association rules."""

    def __init__(self, min_support=0.01, min_confidence=0.2, min_lift=1.0):
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.min_lift = min_lift
        self.transactions = []
        self.frequent = {}
        self.rules = []
        self.popularity = {}

    def fit(self, transactions):
        self.transactions = transactions
        self.frequent = apriori(transactions, self.min_support)
        self.rules = association_rules(self.frequent, self.min_confidence, self.min_lift)
        n = len(transactions)
        counts = Counter(i for b in transactions for i in b)
        self.popularity = {i: c / n for i, c in counts.items()}
        return self

    def recommend(self, cart, top_k=6):
        """Score every item not in the cart using rules whose antecedent is inside the cart.

        score = confidence * lift (the best matching rule wins for each item).
        """
        cart = frozenset(cart)
        best = {}
        if cart:
            for rule in self.rules:
                if not rule["antecedent"] <= cart:
                    continue
                for item in rule["consequent"] - cart:
                    score = rule["confidence"] * rule["lift"]
                    if item not in best or score > best[item]["score"]:
                        best[item] = {
                            "item": item,
                            "score": score,
                            "confidence": rule["confidence"],
                            "lift": rule["lift"],
                            "support": rule["support"],
                            "because": sorted(rule["antecedent"]),
                            "source": "rule",
                        }
        recs = sorted(best.values(), key=lambda r: r["score"], reverse=True)[:top_k]
        # cold start / not enough rules: fill up with best-sellers
        if len(recs) < top_k:
            taken = cart | {r["item"] for r in recs}
            for item, pop in sorted(self.popularity.items(), key=lambda x: -x[1]):
                if item not in taken:
                    recs.append({"item": item, "score": 0, "confidence": None, "lift": None,
                                 "support": pop, "because": [], "source": "popular"})
                if len(recs) >= top_k:
                    break
        return recs

    def frequently_bought_with(self, item, top_k=4):
        """'Customers who bought this also bought' for a single product."""
        return self.recommend([item], top_k)

    def stats(self):
        sizes = [len(b) for b in self.transactions]
        return {
            "transactions": len(self.transactions),
            "avg_basket_size": round(sum(sizes) / len(sizes), 2) if sizes else 0,
            "frequent_itemsets": len(self.frequent),
            "rules": len(self.rules),
            "min_support": self.min_support,
            "min_confidence": self.min_confidence,
        }


if __name__ == "__main__":
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "basket_data", "transactions.csv")
    model = BasketRecommender().fit(load_transactions(path))
    print(model.stats())
    print("\nTop 15 rules by lift:")
    for r in model.rules[:15]:
        print(f"  {set(r['antecedent'])} -> {set(r['consequent'])}  "
              f"sup={r['support']:.3f} conf={r['confidence']:.2f} lift={r['lift']:.2f}")
    print("\nCart {pasta}:", [r["item"] for r in model.recommend(["pasta"])])
