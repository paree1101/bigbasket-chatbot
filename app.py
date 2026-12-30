"""Step 6: the chat screen. Run it with: streamlit run app.py"""

import html
import os
import re

import groq
import streamlit as st

from answer import MODEL, describe, write_reply
from database import get_collection
from hindi import to_english
from names import comparison_sides, fix_spelling
from search import CHEAPEST, DISCOUNT, discount, search, split_question

st.set_page_config(page_title="BigBasket Intelligence (unofficial)", page_icon="🛒")

# On Streamlit Cloud the key comes from Secrets. On your Mac it comes from .env
try:
    if "GROQ_API_KEY" in st.secrets:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
except FileNotFoundError:  # no secrets file on your Mac, which is fine
    pass

# (icon, question sent to the bot, small subtitle)
STARTERS = [
    ("🍿", "Snacks under ₹40", "Quick budget picks"),
    ("🍵", "Best rated green tea", "Explore the green tea range"),
    ("⚖️", "Compare Maggi and Yippee noodles", "Side-by-side brands"),
    ("🥗", "Healthy snacks under ₹100", "Budget-friendly options"),
]

# ---------- Look and feel ----------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {--bg: #0B1210; --surface: #111A16; --line: rgba(132,194,37,.16); --lime: #84C225;
       --text: #F0F4F1; --muted: #8FA396;}

/* Font: not applied to icon spans, or Streamlit's icons turn into words */
.stApp, .stApp p, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp button,
.stApp textarea, .stApp div {font-family: 'Plus Jakarta Sans', sans-serif;}
.stApp {background: var(--bg); color: var(--text);}

/* Hide Streamlit's own menu and footer. The header stays, see-through, because it
   holds the button that reopens the sidebar. */
#MainMenu, footer, [data-testid="stToolbarActions"], [data-testid="stAppDeployButton"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"] {display: none !important;}
header[data-testid="stHeader"] {background: transparent;}
[data-testid="stMainBlockContainer"] {padding-top: 3.2rem; max-width: 860px;}

.hero {position: relative; text-align: center; padding: 2.2rem 1rem 1.6rem; isolation: isolate;}
.hero::before {content: ""; position: absolute; inset: -30px 0 0; z-index: -1; filter: blur(12px);
       background: radial-gradient(ellipse at 50% 35%, rgba(132,194,37,.24),
       rgba(16,120,80,.14) 40%, transparent 70%);}
.live {display: inline-block; border: 1px solid rgba(132,194,37,.45); border-radius: 999px;
       padding: .3rem .85rem; font-size: .76rem; font-weight: 700; color: var(--lime);
       background: rgba(132,194,37,.08); box-shadow: 0 0 22px rgba(132,194,37,.25);}
.hero h1 {font-size: clamp(2rem, 6vw, 3.1rem); font-weight: 800; letter-spacing: -.03em;
       margin: .8rem 0 .4rem; padding: 0; line-height: 1.15;
       background: linear-gradient(100deg, #F0F4F1 20%, #84C225 65%, #34D399);
       -webkit-background-clip: text; background-clip: text; color: transparent;}
.hero p {color: var(--muted); margin: 0;}
.hero small {display: block; color: var(--muted); opacity: .8; margin-top: .5rem; font-size: .72rem;}

[data-testid="stChatMessage"] {background: var(--surface); border: 1px solid var(--line);
       border-radius: 20px; padding: 1rem;}
[data-testid="stChatMessage"]:has(.from-user) {background: rgba(132,194,37,.11);
       border-color: rgba(132,194,37,.32);}

[data-testid="stExpander"] details {border: 1px solid var(--line); border-radius: 18px;
       background: rgba(132,194,37,.05); box-shadow: 0 0 18px rgba(132,194,37,.08);}
[data-testid="stExpander"] summary p {font-size: .8rem; color: var(--lime); font-weight: 600;}

.st-key-starters button {width: 100%; height: 100%; justify-content: flex-start; text-align: left;
       padding: .85rem 1rem; border-radius: 16px; border: 1px solid var(--line);
       background: rgba(17,26,22,.7); backdrop-filter: blur(10px); transition: all .2s ease;}
.st-key-starters button:hover {transform: translateY(-3px); border-color: var(--lime);
       box-shadow: 0 8px 28px rgba(132,194,37,.22); color: var(--text);}
.st-key-starters button p {margin: 0; font-size: .8rem; color: var(--muted); text-align: left;}
.st-key-starters button strong {font-size: .93rem; color: var(--text);}
.st-key-starters button > div, .st-key-starters button > div > span {justify-content: flex-start;}
.st-key-starters button * {white-space: normal !important; overflow: visible !important;
       text-overflow: clip !important;}
.st-key-starters button strong {display: block;}

.cards {display: grid; grid-template-columns: repeat(auto-fill, minmax(215px, 1fr)); gap: .7rem;}
.card {display: flex; flex-direction: column; gap: .45rem; padding: .85rem;
       border: 1px solid var(--line); border-radius: 16px; backdrop-filter: blur(10px);
       background: linear-gradient(160deg, rgba(255,255,255,.045), rgba(255,255,255,.01));
       transition: all .2s ease;}
.card:hover {border-color: var(--lime); box-shadow: 0 0 24px rgba(132,194,37,.2);}
.top {display: flex; justify-content: space-between; align-items: center;}
.cite {color: var(--lime); border: 1px solid rgba(132,194,37,.45); border-radius: 8px;
       padding: 0 .45rem; font-size: .76rem; font-weight: 800;}
.stars {color: #FBBF24; font-size: .78rem; font-weight: 700;}
.name {font-weight: 700; font-size: .92rem; line-height: 1.35; color: var(--text); flex: 1;}
.tags {display: flex; flex-wrap: wrap; gap: .3rem;}
.tag {font-size: .68rem; color: var(--muted); background: rgba(143,163,150,.12);
      border-radius: 6px; padding: .1rem .45rem;}
.price {font-size: 1.3rem; font-weight: 800; color: var(--text); margin-right: .4rem;}
.mrp {color: var(--muted); font-size: .76rem; margin-right: .4rem;}
.off {color: #4ADE80; background: rgba(74,222,128,.13); border-radius: 999px;
      padding: .08rem .45rem; font-size: .68rem; font-weight: 800; white-space: nowrap;}

[data-testid="stBottom"] > div {background: var(--bg);}
[data-testid="stChatInput"] > div {background: var(--surface); border: 1px solid var(--line);
       border-radius: 999px;}
[data-testid="stChatInput"] > div:focus-within {border-color: var(--lime);}

[data-testid="stSidebar"] {background: var(--surface); border-right: 1px solid var(--line);}
.specs {border: 1px solid var(--line); border-radius: 14px; padding: .8rem .9rem;
        background: rgba(132,194,37,.04);}
.specs h4 {margin: 0 0 .4rem; padding: 0; font-size: .72rem; letter-spacing: .08em; color: var(--lime);}
.specs div {display: flex; justify-content: space-between; gap: .6rem; font-size: .76rem;
        padding: .22rem 0; color: var(--muted);}
.specs b {color: var(--text); font-weight: 600; text-align: right;}
.st-key-clear button {border-radius: 12px; border: 1px solid var(--line); background: transparent;}
.st-key-clear button:hover {border-color: var(--lime); color: var(--lime);}
</style>
"""


def rupees(value):
    return f"₹{value:,.2f}".removesuffix(".00")


def stars(rating):
    if rating is None:
        return "Not rated"
    full = int(rating + 0.5)
    return "★" * full + "☆" * (5 - full) + f" {rating:.1f}"


def card(number, p):
    """One product as an HTML card. html.escape keeps product text from acting as HTML."""
    off = discount(p)
    rating = p.get("rating")
    badge = f"★ {rating:.1f}" if rating is not None else "Not rated"
    if off > 0:
        saving = f'<span class="mrp"><s>{rupees(p["market_price"])}</s></span><span class="off">{off}% OFF</span>'
    else:
        saving = ""
    return (
        f'<div class="card"><div class="top"><span class="cite">[{number}]</span>'
        f'<span class="stars">{badge}</span></div>'
        f'<div class="name">{html.escape(p["product"])}</div>'
        f'<div class="tags"><span class="tag">{html.escape(p["brand"])}</span>'
        f'<span class="tag">{html.escape(p["category"])}</span></div>'
        f'<div><span class="price">{rupees(p["sale_price"])}</span>{saving}</div></div>'
    )


# ---------- The pipeline (same steps as before) ----------


@st.cache_resource(show_spinner="Getting the products ready (first visit only)...")
def load_products():
    return get_collection()


@st.cache_data(ttl=3600, max_entries=200, show_spinner=False)
def cached_reply(question, product_text, _products):
    """Repeat questions reuse the answer, which saves your free quota.

    Streamlit compares question and product_text; names starting with _ are ignored.
    """
    return write_reply(question, _products)


def trace_steps(question, products):
    """Describe what search() did with this question. This only reports, it changes nothing."""
    translated = to_english(question)
    words, conditions = split_question(translated)
    words = fix_spelling(words)

    steps = []
    if translated != question:
        steps.append(f"Hindi words translated: {translated}")
    if re.search(DISCOUNT, words, re.IGNORECASE):
        steps.append("Search type: ranked by biggest discount")
    elif re.search(CHEAPEST, words, re.IGNORECASE):
        steps.append("Search type: ranked by lowest price")
    elif sides := comparison_sides(words):
        steps.append("Search type: comparison of " + " and ".join(sides))
    else:
        steps.append("Search type: search by meaning")

    symbols = {"$lt": "below", "$lte": "up to", "$gt": "above", "$gte": "at least"}
    limits = [
        f"{symbols[sign]} {rupees(value)}"
        for condition in conditions
        for sign, value in condition["sale_price"].items()
    ]
    steps.append("Price filter: " + (", ".join(limits) if limits else "none"))
    steps.append(f"Products retrieved from ChromaDB: {len(products)}")
    steps.append(f"Model: {MODEL}" if products else "Model: not called")
    return steps


def pill_label(steps, count):
    """The one-line summary shown before the trace is opened."""
    price = next(s for s in steps if s.startswith("Price filter: ")).removeprefix("Price filter: ")
    price = "no price filter" if price == "none" else price
    return f"⚡ {count} retrieved · {price} · {MODEL.split('/')[-1]}"


def respond(question):
    """Find products, then ask the AI to describe them."""
    products = search(question)
    steps = trace_steps(question, products)
    if not products:
        return "No matching products found.", [], steps
    try:
        product_text = "\n".join(describe(p) for p in products)
        reply = cached_reply(question, product_text, products)
        steps.append("Answer written using only these products")
    except groq.RateLimitError:
        reply = "The free AI limit is used up for now, but here are the matching products."
        steps.append("AI model: free limit reached")
    except groq.GroqError as error:
        print("Groq error:", type(error).__name__)  # shows in the app's logs
        reply = "The AI summary isn't available right now, but here are the matching products."
        steps.append("AI model: unavailable")
    return reply, products, steps


# ---------- The screen ----------


def show(message):
    avatar = "🧑" if message["role"] == "user" else "🛒"
    with st.chat_message(message["role"], avatar=avatar):
        if message["role"] == "user":
            st.html('<span class="from-user"></span>')  # lets the CSS tint your bubble
            st.markdown(message["text"])
            return
        with st.expander(pill_label(message["steps"], len(message["products"]))):
            st.markdown("\n".join(f"- {step}" for step in message["steps"]))
        st.markdown(message["text"])
        if message["products"]:
            cards = "".join(card(i, p) for i, p in enumerate(message["products"], 1))
            st.html(f'<div class="cards">{cards}</div>')


def pick_starter(text):
    st.session_state.pending = text


def clear_chat():
    st.session_state.messages = []


st.html(CSS)

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.html(
        '<div class="specs"><h4>PIPELINE SPECS</h4>'
        "<div>Embeddings<b>all-MiniLM-L6-v2</b></div>"
        "<div>Vector DB<b>ChromaDB · cosine</b></div>"
        "<div>Top-K<b>5 (3 per side to compare)</b></div>"
        f"<div>Model<b>{MODEL.split('/')[-1]} · Groq</b></div></div>"
    )
    st.button("🗑️ Clear chat", key="clear", on_click=clear_chat, use_container_width=True)
    st.caption("Each question is answered on its own.")
    st.caption(
        "Prices come from an old public dataset, not the live website. "
        "Data: [BigBasket Entire Product List](https://www.kaggle.com/datasets/surajjha101/"
        "bigbasket-entire-product-list-28k-datapoints) on Kaggle, CC BY-NC-SA 4.0, cleaned."
    )

count = load_products().count()  # the real number of products in the database
st.html(
    f'<div class="hero"><span class="live">● LIVE · {count:,} Products</span>'
    "<h1>BigBasket Intelligence</h1>"
    "<p>Grocery answers grounded in a real product catalogue, powered by RAG.</p>"
    "<small>Unofficial student project · not affiliated with BigBasket</small></div>"
)

for message in st.session_state.messages:
    show(message)

typed = st.chat_input("Ask about products, prices or discounts", max_chars=200)
question = typed or st.session_state.pop("pending", None)
if question:
    user_message = {"role": "user", "text": question}
    show(user_message)
    with st.spinner("Searching the catalogue..."):
        reply, products, steps = respond(question)
    bot_message = {"role": "assistant", "text": reply, "products": products, "steps": steps}
    show(bot_message)
    st.session_state.messages += [user_message, bot_message]

# Starter cards, two per row, just above the chat box
with st.container(key="starters"):
    for row in (0, 2):
        for column, number in zip(st.columns(2), (row, row + 1)):
            icon, title, subtitle = STARTERS[number]
            column.button(
                f"{icon} **{title}**\n\n{subtitle}",
                key=f"starter_{number}",
                on_click=pick_starter,
                args=(title,),
                use_container_width=True,
            )
