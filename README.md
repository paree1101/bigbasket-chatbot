# Grocery Chatbot (RAG)

Ask for groceries in plain English, for example "healthy snacks under 100 rupees".
Built with Pandas, ChromaDB, Streamlit and a model hosted by Groq.

This is a student project. It is not affiliated with BigBasket.

## Data
[BigBasket Entire Product List](https://www.kaggle.com/datasets/surajjha101/bigbasket-entire-product-list-28k-datapoints)
from Kaggle, licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
The files in `data/` are a cleaned version and embeddings made from it, shared under the same licence.

## Run locally
    python -m pip install -r requirements.txt
    # put GROQ_API_KEY=your-key in a file called .env
    streamlit run app.py
