"""Step 3: store the cleaned products in ChromaDB so they can be searched by meaning."""

import sys

import chromadb
import pandas as pd

CLEAN_FILE = "data/products_clean.csv"
DB_FOLDER = "chroma_db"
COLLECTION_NAME = "products"
BATCH_SIZE = 500


def make_document(row):
    """The text ChromaDB reads to understand what a product is."""
    return (
        f"{row['product']}. Brand: {row['brand']}. "
        f"Category: {row['category']}, {row['sub_category']}, {row['type']}. "
        f"{row['description'][:500]}"
    )


def make_metadata(row):
    """Exact facts, kept separately so we can filter on them later."""
    metadata = {
        "product": row["product"],
        "brand": row["brand"],
        "category": row["category"],
        "sub_category": row["sub_category"],
        "type": row["type"],
        "sale_price": float(row["sale_price"]),
        "market_price": float(row["market_price"]),
    }
    if pd.notna(row["rating"]):  # ChromaDB can't store an empty value, so leave it out
        metadata["rating"] = float(row["rating"])
    return metadata


def main():
    # 1. Load the cleaned file
    products = pd.read_csv(CLEAN_FILE)

    # Optional: "python build_index.py 500" loads only 500 random products, for a quick try
    if len(sys.argv) > 1:
        products = products.sample(int(sys.argv[1]), random_state=1)

    # 2. Open (or create) the database, which is saved in a folder on your Mac
    client = chromadb.PersistentClient(path=DB_FOLDER)
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        configuration={"hnsw": {"space": "cosine"}},  # how "similar meaning" is measured
    )

    # 3. Add the products in small batches, so you can see progress
    rows = products.to_dict("records")
    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start : start + BATCH_SIZE]
        collection.upsert(
            ids=[str(row["product_id"]) for row in batch],
            documents=[make_document(row) for row in batch],
            metadatas=[make_metadata(row) for row in batch],
        )
        print(f"Added {start + len(batch)} of {len(rows)}")

    print("Products in the database:", collection.count())

    # 4. Try one search
    results = collection.query(query_texts=["healthy snacks"], n_results=3)
    print("\nTop 3 for 'healthy snacks':")
    for item in results["metadatas"][0]:
        print(f"- {item['product']} ({item['brand']}), Rs {item['sale_price']}")


# Only build when run directly, not when another file borrows a function from here
if __name__ == "__main__":
    main()
