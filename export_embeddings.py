"""Save the numbers ChromaDB already worked out, so they can go on GitHub."""

import numpy as np

from database import EMBEDDINGS_FILE, FOLDER, COLLECTION_NAME, DB_FOLDER
import chromadb

collection = chromadb.PersistentClient(path=str(FOLDER / DB_FOLDER)).get_collection(COLLECTION_NAME)
data = collection.get(include=["embeddings"])

np.savez_compressed(
    EMBEDDINGS_FILE,
    ids=np.array([int(i) for i in data["ids"]]),
    vectors=np.asarray(data["embeddings"], dtype="float16"),  # half the size
)
print("Saved", len(data["ids"]), "embeddings to", EMBEDDINGS_FILE.name)
