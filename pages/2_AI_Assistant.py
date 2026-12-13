import streamlit as st

import database as db
from gemini_ai import GeminiError, chat, generate_recipes
from utils.helpers import inventory_df, items_for_ai

db.init_db()
st.title("🤖 AI Assistant")

df = inventory_df()
items = items_for_ai(df)

tab_chat, tab_recipes = st.tabs(["💬 Chat", "🍳 Recipes"])

with tab_chat:
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    top = st.columns([6, 1])
    top[0].caption("Apne inventory ke baare mein kuch bhi poochein (Urdu/English).")
    if top[1].button("Clear"):
        st.session_state.chat_history = []
        st.rerun()

    for m in st.session_state.chat_history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if q := st.chat_input("e.g. Aaj dinner mein kya banayen?"):
        with st.chat_message("user"):
            st.markdown(q)
        with st.chat_message("assistant"):
            with st.spinner("Soch raha hun..."):
                try:
                    ans = chat(st.session_state.chat_history, q, items)
                except GeminiError as e:
                    ans = f"⚠️ {e}"
            st.markdown(ans)
        st.session_state.chat_history += [{"role": "user", "content": q}, {"role": "assistant", "content": ans}]

with tab_recipes:
    c1, c2, c3 = st.columns(3)
    servings = c1.number_input("Servings", 1, 12, 4)
    cuisine = c2.text_input("Cuisine", "Pakistani")
    diet = c3.text_input("Dietary needs", placeholder="halal, vegetarian ...")
    if not items:
        st.info("Pehle inventory mein items add karein.")
    elif st.button("✨ Generate recipes", type="primary"):
        with st.spinner("Recipes ban rahi hain..."):
            try:
                st.session_state["recipes"] = generate_recipes(items, servings, cuisine, diet)
            except GeminiError as e:
                st.error(str(e))
    for r in st.session_state.get("recipes", []):
        with st.expander(f"🍽️ {r.get('title')} — ⏱️ {r.get('time_minutes')} min", expanded=True):
            st.markdown("**Inventory se:** " + ", ".join(r.get("uses", [])))
            extra = r.get("extra_needed", [])
            st.markdown("**Extra chahiye:** " + (", ".join(extra) if extra else "kuch nahi ✅"))
            for i, s in enumerate(r.get("steps", []), 1):
                st.write(f"{i}. {s}")
            st.info("💡 " + r.get("storage_tip", ""))
