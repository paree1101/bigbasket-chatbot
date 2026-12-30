"""Step 2: load the raw BigBasket file, clean it, and save a new copy."""

import html
import re

import pandas as pd

RAW_FILE = "data/bigbasket_products.csv"
CLEAN_FILE = "data/products_clean.csv"

# Some characters were garbled before the file reached us. Swap back the common ones.
GARBLED = {"â€™": "'", "â€˜": "'", "â€œ": '"', "â€“": "-", "Ã©": "é"}


def clean_text(text):
    """Tidy one piece of text."""
    if pd.isna(text):
        return text  # leave missing values for the steps below
    text = html.unescape(text)  # "&amp;" becomes "&"
    for bad, good in GARBLED.items():
        text = text.replace(bad, good)
    text = re.sub(r"[ÃÂ][^\sA-Za-z0-9]*", " ", text)  # remove leftover junk
    return " ".join(text.split())  # turn repeated spaces and line breaks into one space


# 1. Load
products = pd.read_csv(RAW_FILE)
print("Rows loaded:", len(products))

# 2. Give the ID column a clearer name
products = products.rename(columns={"index": "product_id"})

# 3. Tidy the text columns
text_columns = ["product", "category", "sub_category", "brand", "type", "description"]
for column in text_columns:
    products[column] = products[column].apply(clean_text)

# 4. Handle missing values (missing ratings stay empty: we don't invent them)
products = products.dropna(subset=["product"])
products["brand"] = products["brand"].fillna("Unknown")
products["description"] = products["description"].fillna("No description available.")

# 5. Remove duplicates: rows where everything except the ID is the same
columns_to_compare = [c for c in products.columns if c != "product_id"]
products = products.drop_duplicates(subset=columns_to_compare)

# 6. Save a new file, leaving the original untouched
products.to_csv(CLEAN_FILE, index=False)

print("Rows saved:", len(products))
print("\nMissing values:")
print(products.isna().sum())
print("\nSample:")
print(products[["product", "brand", "sale_price", "rating"]].head())
