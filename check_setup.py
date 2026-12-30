import sys

import chromadb
import pandas as pd
import streamlit

print("Python:", sys.version.split()[0])

products = pd.read_csv("data/bigbasket_products.csv")
print("Rows and columns:", products.shape)
print(products.columns.tolist())