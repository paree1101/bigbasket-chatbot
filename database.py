"""Open the product database, rebuilding it from saved numbers if it isn't there.

The database folder is too big to upload to GitHub, so we upload the embeddings
(data/embeddings.npz) and rebuild the database from them on Streamlit Cloud.
"""

import threading
from pathlib import Path

import chromadb
import numpy as np
import pandas as pd

from build_index import BATCH_SIZE, CLEAN_FILE, COLLECTION_NAME, DB_FOLDER, make_metadata

FOLDER = Path(__file__).parent
EMBEDDINGS_FILE = FOLDER / "data" / "embeddings.npz"

_collection = None
_lock = threading.Lock()  # stops two visitors from building it at the same time


def get_collection():
    global _collection
    with _lock:
        if _collection is None:
            client = chromadb.PersistentClient(path=str(FOLDER / DB_FOLDER))
            collection = client.get_or_create_collection(
                name=COLLECTION_NAME, configuration={"hnsw": {"space": "cosine"}}
            )
            saved = np.load(EMBEDDINGS_FILE)
            if collection.count() < len(saved["ids"]):
                fill(collection, saved["ids"], saved["vectors"].astype("float32"))
            _collection = collection
    return _collection


def fill(collection, ids, vectors):
    products = pd.read_csv(FOLDER / CLEAN_FILE).set_index("product_id", drop=False)
    for start in range(0, len(ids), BATCH_SIZE):
        batch = ids[start : start + BATCH_SIZE]
        collection.upsert(
            ids=[str(i) for i in batch],
            embeddings=vectors[start : start + BATCH_SIZE],
            metadatas=[make_metadata(row) for row in products.loc[batch].to_dict("records")],
        )
