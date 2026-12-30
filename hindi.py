"""Turn common Hindi grocery words into English, because the search model reads English."""

import re

HINDI_WORDS = {
    "pyaaz": "onion", "pyaz": "onion", "kanda": "onion",
    "aloo": "potato", "aalu": "potato",
    "tamatar": "tomato", "adrak": "ginger", "lehsun": "garlic", "lahsun": "garlic",
    "mirchi": "chilli", "nimbu": "lemon", "palak": "spinach", "gobi": "cauliflower",
    "doodh": "milk", "dahi": "curd", "makhan": "butter",
    "chawal": "rice", "cheeni": "sugar", "chini": "sugar", "namak": "salt",
    "tel": "oil", "haldi": "turmeric", "jeera": "cumin", "sabun": "soap",
    "sasta": "cheapest", "sasti": "cheapest", "saste": "cheapest",
    "chai": "tea", "anda": "egg", "ande": "eggs",
}

# Question words that aren't part of any product ("pyaaz ka rate kya hai")
HINDI_FILLER = r"\b(?:ka|ki|ke|kya|hai|hain|kitna|kitne|kitni|batao|dikhao|bhav|bhaav|daam|rate|sabse|wala|wali)\b"


def to_english(question):
    """'pyaaz ka rate kya hai' -> 'onion'. English questions are left alone."""
    words = re.findall(r"[a-z]+", question.lower())
    if not any(word in HINDI_WORDS for word in words):
        return question
    text = re.sub(HINDI_FILLER, " ", question, flags=re.IGNORECASE)
    text = re.sub(r"[A-Za-z]+", lambda m: HINDI_WORDS.get(m[0].lower(), m[0]), text)
    return " ".join(text.split())
