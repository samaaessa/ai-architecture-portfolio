"""Recommendation Service: 'bought together' from past orders, plus products like those just viewed."""
from collections import Counter

PRODUCTS = {"Running shoes": "shoes", "Trail shoes": "shoes", "Sports socks": "clothing", "Sports jacket": "clothing",
            "Phone": "electronics", "Phone case": "electronics", "Wireless earbuds": "electronics", "Backpack": "bags", "Water bottle": "sports"}
BASKETS = [  # made-up past purchases; the nightly job would read these from the Orders System
    {"Running shoes", "Sports socks", "Water bottle"}, {"Running shoes", "Sports socks"}, {"Running shoes", "Sports jacket"},
    {"Phone", "Phone case"}, {"Phone", "Phone case", "Wireless earbuds"}, {"Backpack", "Water bottle"},
]


def recommend(bought, viewed=(), top=3):
    scores = Counter({p: 0 for p in PRODUCTS})
    for basket in BASKETS:
        for product in basket:
            scores[product] += 0.1 + len(basket & set(bought))
    for product in viewed:
        for other, category in PRODUCTS.items():
            scores[other] += 2 * (category == PRODUCTS[product])
    skip = {*bought, *viewed}
    return [p for p, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0])) if p not in skip][:top]
