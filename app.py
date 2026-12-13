import streamlit as st

import database as db
from utils.helpers import inventory_df, history_df, SOON_DAYS

st.set_page_config(page_title="AI Food Waste Reduction", page_icon="🥗", layout="wide")
db.init_db()


def dashboard():
    st.title("🥗 AI Food Waste Reduction System")
    st.caption("Smart food inventory and AI-powered waste prevention")

    inv, hist = inventory_df(), history_df()
    expired = inv[inv["days_left"] < 0]
    soon = inv[(inv["days_left"] >= 0) & (inv["days_left"] <= SOON_DAYS)]
    wasted = hist[hist["action"] == "wasted"]
    consumed = hist[hist["action"] == "consumed"]
    total_closed = len(wasted) + len(consumed)
    saved_pct = (len(consumed) / total_closed * 100) if total_closed else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Food items", len(inv))
    c2.metric("⚠️ Expiring soon", len(soon))
    c3.metric("🔴 Expired", len(expired))
    c4.metric("♻️ Saved from waste", f"{saved_pct:.0f}%", help="Consumed / (consumed + wasted)")

    if len(expired):
        st.error(f"{len(expired)} item(s) expire ho chuke hain: " + ", ".join(expired["name"]))
    if len(soon):
        st.warning("Jald use karein: " + ", ".join(f"{r.name} ({r.days_left}d)" for r in soon.itertuples()))

    st.subheader("📦 Current Inventory")
    if inv.empty:
        st.info("Inventory khali hai. **Food Inventory** page par items add karein ya photo scan karein.")
    else:
        st.dataframe(
            inv[["name", "category", "quantity", "unit", "expiry_date", "days_left", "status"]],
            hide_index=True,
        )

    if len(wasted):
        st.metric("💸 Total waste cost", f"PKR {wasted['cost'].sum():,.0f}")


pages = [
    st.Page(dashboard, title="Dashboard", icon="📊", default=True),
    st.Page("pages/1_Food_Inventory.py", title="Food Inventory", icon="📦"),
    st.Page("pages/2_AI_Assistant.py", title="AI Assistant", icon="🤖"),
    st.Page("pages/3_Analytics.py", title="Analytics", icon="📈"),
    st.Page("pages/4_Recommendations.py", title="Recommendations", icon="💡"),
]
st.navigation(pages).run()
