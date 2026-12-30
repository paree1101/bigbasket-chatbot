"""Step 4: find matching products, with exact price filters and repeats hidden."""

import re
import sys

from database import get_collection
from hindi import to_english
from names import comparison_filters, comparison_sides, fix_spelling, kind_filter

# A price such as "100", "1,000", "Rs 100" or "₹100 rupees".
# It is not a price if a unit follows, as in "under 500 g" or "above 4 stars".
PRICE = (
    r"(?:rs\.?\s*|inr\s*|₹\s*)?"
    r"(\d[\d,]*(?:\.\d+)?)"
    r"(?![\d]|[.,]\d)"
    r"(?!\s*(?:%|(?:g|gm|gms|kg|ml|l|litres?|liters?|pcs?|pieces?|stars?|ratings?|months?|years?)\b))"
    r"(?:\s*(?:rupees|rs\b))?"
)

# Words people use, and the ChromaDB comparison each one means
LIMITS = {
    r"under|below|less than|cheaper than": "$lt",  # less than
    r"within|up ?to|at most": "$lte",  # less than or equal
    r"above|over|more than": "$gt",  # greater than
    r"at least": "$gte",  # greater than or equal
}


def to_number(text):
    return float(text.replace(",", ""))


def split_question(question):
    """Separate the price limits from the words to search for."""
    conditions = []

    # "between 100 and 200"
    between = rf"\bbetween\s+{PRICE}\s*(?:and|to|-)\s*{PRICE}"
    match = re.search(between, question, re.IGNORECASE)
    if match:
        low, high = sorted([to_number(match[1]), to_number(match[2])])
        conditions += [{"sale_price": {"$gte": low}}, {"sale_price": {"$lte": high}}]
        question = question.replace(match[0], " ")

    # "under 100", "above 500" and so on
    for words, comparison in LIMITS.items():
        pattern = rf"\b(?:{words})\s+{PRICE}"
        match = re.search(pattern, question, re.IGNORECASE)
        if match:
            conditions.append({"sale_price": {comparison: to_number(match[1])}})
            question = question.replace(match[0], " ")

    return " ".join(question.split()), conditions


def run_query(text, conditions, how_many):
    """One search of the database, with repeats removed."""
    # ChromaDB wants one condition on its own, or several joined with "$and"
    where = None
    if len(conditions) == 1:
        where = conditions[0]
    elif conditions:
        where = {"$and": conditions}

    results = get_collection().query(
        query_texts=[text],
        n_results=how_many * 5,  # ask for extra, because some are repeats
        where=where,
    )

    # Keep the first copy of each product
    products, seen = [], set()
    for item in results["metadatas"][0]:
        key = (item["product"].lower(), item["brand"].lower(), item["sale_price"])
        if key not in seen:
            seen.add(key)
            products.append(item)
    return products[:how_many]


# Words that ask about savings, and other words that aren't part of a product name
DISCOUNT = r"\b(?:discounts?|discounted|offers?|deals?)\b"
CHEAPEST = r"\b(?:cheapest|cheap|lowest priced?|lowest cost|least expensive)\b"
RANK_FILLER = r"\b(?:which|what|show|me|has|have|the|a|an|is|are|on|with|for|of|biggest|best|highest|most|maximum|max|price|priced|one)\b"


def discount(item):
    """How much cheaper than the original price, in percent."""
    return round(100 * (item["market_price"] - item["sale_price"]) / item["market_price"])


def ranked(words, conditions, how_many, order):
    """Find all products of the kind asked about, then sort them using `order`."""
    words = re.sub(f"{DISCOUNT}|{CHEAPEST}|{RANK_FILLER}|[?]", " ", words, flags=re.IGNORECASE)
    words = " ".join(words.split())
    closest = run_query(words or "groceries", conditions, 1)
    kind = kind_filter(words, closest[0]["category"]) if closest else None
    if kind:  # look through every product of this kind, not just the closest few
        matches = run_query(words, conditions + [kind], 1000)
    else:
        matches = run_query(words or "groceries", conditions, 200)
    return sorted(matches, key=order)[:how_many]


def search(question, how_many=5):
    """Return matching products. A comparison gets a few products for each side."""
    words, conditions = split_question(to_english(question))
    words = fix_spelling(words)

    if re.search(DISCOUNT, words, re.IGNORECASE):
        return ranked(words, conditions, how_many, lambda item: -discount(item))
    if re.search(CHEAPEST, words, re.IGNORECASE):
        return ranked(words, conditions, how_many, lambda item: item["sale_price"])

    sides = comparison_sides(words)
    if not sides:
        return run_query(words or question, conditions, how_many)

    products = []
    for side, name_filter in zip(sides, comparison_filters(sides)):
        extra = [name_filter] if name_filter else []
        products += run_query(side, conditions + extra, 3)
    return products


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "healthy snacks under 100 rupees"
    print("Question:", question)

    found = search(question)
    if not found:
        print("No matching products found.")
    for item in found:
        rating = item.get("rating", "not rated")
        print(f"- {item['product']} ({item['brand']}) | Rs {item['sale_price']} | rating: {rating}")
