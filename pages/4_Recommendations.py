import streamlit as st

import database as db
from gemini_ai import GeminiError, get_recommendations
from utils.helpers import history_df, inventory_df, items_for_ai

db.init_db()
st.title("💡 Recommendations")

inv, hist = inventory_df(), history_df()

if inv.empty:
    st.info("Recommendations ke liye pehle inventory mein items add karein.")
    st.stop()

if st.button("✨ Get smart recommendations", type="primary"):
    with st.spinner("Gemini analyse kar raha hai..."):
        try:
            st.session_state["recs"] = get_recommendations(items_for_ai(inv), hist.astype(str).to_dict("records"))
        except GeminiError as e:
            st.error(str(e))

recs = st.session_state.get("recs")
if recs:
    st.subheader("🔥 Pehle yeh karein")
    for p in recs.get("priority_actions", []):
        st.markdown(f"- **{p.get('item')}** → {p.get('action')}  \n  _{p.get('reason')}_")

    st.subheader("🛒 Shopping tips")
    for t in recs.get("shopping_tips", []):
        st.markdown(f"- {t}")

    st.subheader("🧊 Storage tips")
    for s in recs.get("storage_tips", []):
        st.markdown(f"- **{s.get('item')}**: {s.get('tip')}")
