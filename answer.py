"""Step 5: let an AI model (hosted by Groq) answer using only the products we found."""

import sys
from pathlib import Path

import groq
from dotenv import load_dotenv

from search import discount, search

# On your Mac this reads GROQ_API_KEY from the .env file
load_dotenv(Path(__file__).with_name(".env"))

MODEL = "openai/gpt-oss-20b"

RULES = """You are a shopping assistant for a BigBasket product list.
Answer using ONLY the products listed by the user.
Never invent products, prices, ratings or health claims.
Prices are in rupees. The question may be in Hindi written in English letters.
Products are listed biggest discount first when the question is about discounts,
and cheapest first when it asks for the cheapest.
If a product is "not rated", do not give it a rating.
If none of the products fit the question, say so.
Keep the answer short: recommend up to 3 products, one line each.
If the question compares brands, show products from each brand with their prices.
Pack sizes are often unknown, so say that prices may not be for the same size."""


def describe(item):
    """One product as one line of text for the model."""
    return (
        f"- {item['product']} | brand: {item['brand']} | type: {item['type']} "
        f"| price: Rs {item['sale_price']} | original price: Rs {item['market_price']} "
        f"| discount: {discount(item)}% | rating: {item.get('rating', 'not rated')}"
    )


def write_reply(question, products):
    """Ask the AI to answer the question using these products."""
    product_list = "\n".join(describe(item) for item in products)
    client = groq.Groq()  # finds GROQ_API_KEY by itself
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": RULES},
            {"role": "user", "content": f"Products:\n{product_list}\n\nQuestion: {question}"},
        ],
        temperature=0,  # stick to the facts, less creativity
        reasoning_effort="low",  # less "thinking", so fewer tokens used
        max_completion_tokens=1000,
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "healthy snacks under 100 rupees"
    print("Question:", question)

    products = search(question)
    if not products:
        sys.exit("No matching products found.")

    try:
        print("\n" + write_reply(question, products))
    except groq.AuthenticationError:
        sys.exit("Groq rejected the key. Check GROQ_API_KEY in your .env file.")
    except groq.RateLimitError:
        sys.exit("Free limit reached. Wait a while and try again.")
    except groq.GroqError as error:
        sys.exit(f"Couldn't get an answer from Groq: {error}")

    print("\nProducts the AI was given:")
    for item in products:
        print(describe(item))
