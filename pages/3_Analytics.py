import streamlit as st

import database as db
from gemini_ai import GeminiError, analyze_waste
from utils.helpers import history_df, inventory_df

db.init_db()
st.title("📈 Analytics")

inv, hist = inventory_df(), history_df()
wasted = hist[hist["action"] == "wasted"]
consumed = hist[hist["action"] == "consumed"]

c1, c2, c3 = st.columns(3)
c1.metric("Wasted items", len(wasted))
c2.metric("Consumed items", len(consumed))
c3.metric("Waste cost", f"PKR {wasted['cost'].sum():,.0f}")

left, right = st.columns(2)
with left:
    st.subheader("Inventory by category")
    if inv.empty:
        st.caption("Data nahi hai.")
    else:
        st.bar_chart(inv.groupby("category")["quantity"].sum())

    st.subheader("Expiry timeline")
    if not inv.empty:
        st.bar_chart(inv.groupby("days_left")["id"].count().rename("items"))

with right:
    st.subheader("Waste by reason")
    if wasted.empty:
        st.caption("Abhi koi waste record nahi.")
    else:
        st.bar_chart(wasted.groupby("reason")["cost"].sum())

    st.subheader("Waste cost over time")
    if not wasted.empty:
        st.line_chart(wasted.groupby(wasted["date"].dt.date)["cost"].sum())

st.divider()
if hist.empty:
    st.info("AI insights ke liye pehle kuch items consumed/wasted mark karein.")
elif st.button("🧠 AI insights", type="primary"):
    with st.spinner("Analysis ho raha hai..."):
        try:
            st.markdown(analyze_waste(hist.astype(str).to_dict("records")))
        except GeminiError as e:
            st.error(str(e))
