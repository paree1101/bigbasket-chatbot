"""Help the search with brand names: fix near-miss spellings and handle comparisons."""

import difflib
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

PRODUCTS_FILE = Path(__file__).parent / "data" / "products_clean.csv"

# Words that ask for a comparison but aren't part of any product
COMPARE = r"\b(?:compare|comparison|comparision|versus|vs\.?|difference between)(?!\w)"
FILLER = r"\b(?:price|prices|cost|of|the|between|which|is|better|cheaper)\b"


def words_in(text):
    return re.findall(r"[a-z]+", str(text).lower())


@lru_cache(maxsize=1)  # read the file only once
def load_names():
    products = pd.read_csv(PRODUCTS_FILE)
    known = {w for column in ["product", "brand", "type"] for text in products[column] for w in words_in(text)}
    brand_words = sorted({w for text in products["brand"] for w in words_in(text)})
    return products, known, brand_words


def fix_spelling(question):
    """Swap a word we've never seen for a very similar brand name: maggie -> maggi."""
    _, known, brand_words = load_names()

    def fix(match):
        word = match[0]
        ordinary = re.fullmatch(f"{COMPARE}|{FILLER}", word, re.IGNORECASE)
        if len(word) < 5 or word.lower() in known or ordinary:
            return word
        close = difflib.get_close_matches(word.lower(), brand_words, n=1, cutoff=0.83)  # 1.0 = identical
        return close[0] if close else word

    return re.sub(r"[A-Za-z]+", fix, question)


def comparison_sides(question):
    """'maggi and yippee price comparison' -> ['maggi', 'yippee']. Otherwise []."""
    if not re.search(COMPARE, question, re.IGNORECASE):
        return []
    text = re.sub(COMPARE, " and ", question, flags=re.IGNORECASE)
    text = re.sub(FILLER, " ", text, flags=re.IGNORECASE)
    parts = re.split(r"\band\b|\bwith\b|,|&|\?", text, flags=re.IGNORECASE)
    sides = [" ".join(part.split()) for part in parts if part.strip()]
    return sides if len(sides) in (2, 3) else []


def products_named(side, split=True):
    """Products whose name or brand contains every word of this side."""
    products, _, _ = load_names()
    text = products["product"] + " " + products["brand"]
    match = pd.Series(True, index=products.index)
    for word in words_in(side) if split else side.split():
        match &= text.str.contains(rf"\b{word}\b", case=False)
    return products[match]


def comparison_filters(sides):
    """One ChromaDB filter per side, kept to the kind of product they all sell."""
    found = [products_named(side) for side in sides]
    shared = set.intersection(*(set(f["type"]) for f in found))
    filters = []
    for rows in found:
        if shared:  # e.g. Maggi and YiPPee both sell instant noodles
            rows = rows[rows["type"].isin(shared)]
        names = sorted(set(rows["product"]))
        filters.append({"product": {"$in": names}} if names else None)
    return filters


def kind_filter(words, likely_category):
    """A filter for every product of the kind asked about, such as 'olive oil'."""
    products, _, _ = load_names()
    wanted = [w.rstrip("s") for w in words_in(words)]
    if not wanted:
        return None

    def is_kind(product_type):
        """The type must END with the last word: 'Basmati Rice', not 'Rice & Flours'."""
        has_all = all(re.search(rf"\b{w}s?\b", product_type, re.IGNORECASE) for w in wanted)
        return has_all and words_in(product_type)[-1].rstrip("s") == wanted[-1]

    named = products_named(" ".join(f"{w}s?" for w in wanted), split=False)
    typed = products[products["type"].map(is_kind)]

    # Best: name and type both agree. Then the name, in the likeliest category. Then the type.
    both = named[named["type"].map(is_kind)]
    nearby = named[named["category"] == likely_category]
    # Drop rare types, such as a hair colour with "shampoo" in its name
    share = nearby["type"].map(nearby["type"].value_counts(normalize=True))
    nearby = nearby[share >= 0.10]
    if len(both) < len(nearby) / 2:  # the type would hide most of them, so skip it
        both = both.iloc[0:0]
    for rows in [both, nearby, named, typed]:
        if len(rows):
            return {"product": {"$in": sorted(set(rows["product"]))}}
    return None
