"""All Gemini API calls live here."""
import json
import os
import re
import time

import streamlit as st
from google import genai
from google.genai import types

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

DEFAULT_MODEL = "gemini-2.5-flash"

SYSTEM_PROMPT = (
    "You are a friendly food-waste-reduction assistant. Prioritise ingredients that expire soon, "
    "give practical, safe advice, and keep answers concise. If the user writes in Roman Urdu, "
    "reply in simple Roman Urdu."
)


class GeminiError(Exception):
    """Raised for any Gemini-related problem (missing key, quota, bad output)."""


def _api_key():
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")


@st.cache_resource(show_spinner=False)
def _client(key: str):
    return genai.Client(api_key=key)


def _generate(contents, json_mode=False, model=DEFAULT_MODEL, retries=3):
    key = _api_key()
    if not key:
        raise GeminiError("GEMINI_API_KEY nahi mili. .env ya .streamlit/secrets.toml mein add karein.")
    cfg = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.6,
        response_mime_type="application/json" if json_mode else "text/plain",
    )
    last = None
    for attempt in range(retries):
        try:
            resp = _client(key).models.generate_content(model=model, contents=contents, config=cfg)
            if not resp.text:
                raise GeminiError("Gemini ne khali jawab diya. Dobara koshish karein.")
            return resp.text
        except GeminiError:
            raise
        except Exception as e:  # network / quota / overload
            last = e
            msg = str(e).lower()
            if any(t in msg for t in ("429", "503", "overloaded", "unavailable", "timeout")):
                time.sleep(2 ** attempt)
                continue
            break
    raise GeminiError(f"Gemini API error: {last}")


def _parse_json(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise GeminiError(f"AI ka jawab JSON nahi tha: {e}")


def _inventory_text(items):
    if not items:
        return "Inventory khali hai."
    return "\n".join(
        f"- {i['name']} ({i['quantity']} {i['unit']}), {i['category']}, expires in {i['days_left']} days"
        for i in items
    )


# --------------------------------------------------------------- public API
def chat(history, question, items):
    """history: list of {'role': 'user'|'assistant', 'content': str}"""
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-8:])
    prompt = (
        f"Current inventory:\n{_inventory_text(items)}\n\nConversation so far:\n{convo}\n\n"
        f"user: {question}\nassistant:"
    )
    return _generate(prompt)


def generate_recipes(items, servings=4, cuisine="Pakistani", diet="", count=3):
    prompt = f"""Inventory:\n{_inventory_text(items)}
Create {count} recipes for {servings} servings, cuisine: {cuisine}, dietary needs: {diet or 'none'}.
Use items that expire soonest first and keep extra ingredients minimal.
Return ONLY a JSON list of objects with keys: title, time_minutes (int), uses (list of strings),
extra_needed (list of strings), steps (list of strings), storage_tip (string)."""
    data = _parse_json(_generate(prompt, json_mode=True))
    return data if isinstance(data, list) else data.get("recipes", [])


def get_recommendations(items, history):
    wasted = [h for h in history if h["action"] == "wasted"][:30]
    prompt = f"""Inventory:\n{_inventory_text(items)}
Recent wasted items: {[(h['item_name'], h['reason']) for h in wasted]}
Return ONLY JSON with keys:
priority_actions: list of {{item, action, reason}} (what to use/freeze/share first),
shopping_tips: list of strings,
storage_tips: list of {{item, tip}}."""
    return _parse_json(_generate(prompt, json_mode=True))


def analyze_waste(history):
    prompt = f"""Analyse this household food history: {history[:100]}
Give: main causes of waste, 3 specific actions to reduce it, and one weekly habit.
Use short markdown bullet points."""
    return _generate(prompt)


def detect_items_from_image(image_bytes, mime_type="image/jpeg"):
    part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    prompt = """Identify the food items in this image. Return ONLY a JSON list of objects with keys:
name, category (one of Fruits, Vegetables, Dairy, Meat, Grains, Bakery, Beverages, Snacks, Other),
quantity (number), unit (pcs, kg, g, L, ml, pack), shelf_life_days (int, realistic estimate)."""
    data = _parse_json(_generate([part, prompt], json_mode=True))
    return data if isinstance(data, list) else data.get("items", [])
