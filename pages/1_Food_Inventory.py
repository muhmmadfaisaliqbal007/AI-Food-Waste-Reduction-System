from datetime import date, timedelta

import streamlit as st

import database as db
from gemini_ai import GeminiError, detect_items_from_image
from utils.helpers import CATEGORIES, UNITS, inventory_df

db.init_db()
st.title("📦 Food Inventory")

tab_add, tab_scan, tab_manage = st.tabs(["➕ Add item", "📷 Scan photo", "🛠️ Manage"])

with tab_add:
    with st.form("add_item", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Name *")
        category = c2.selectbox("Category", CATEGORIES)
        c3, c4, c5, c6 = st.columns(4)
        qty = c3.number_input("Quantity", min_value=0.0, value=1.0, step=0.5)
        unit = c4.selectbox("Unit", UNITS)
        expiry = c5.date_input("Expiry date", value=date.today() + timedelta(days=7))
        price = c6.number_input("Price (PKR)", min_value=0.0, step=10.0)
        if st.form_submit_button("Add to inventory", type="primary"):
            if not name.strip():
                st.error("Item ka naam zaroori hai.")
            else:
                db.add_item(name, category, qty, unit, expiry, price)
                st.success(f"✅ {name} add ho gaya!")

with tab_scan:
    st.caption("Fridge ya groceries ki photo se Gemini items detect karega.")
    source = st.radio("Source", ["Upload", "Camera"], horizontal=True)
    img = (st.file_uploader("Photo", type=["jpg", "jpeg", "png"]) if source == "Upload"
           else st.camera_input("Photo lein"))
    if img is not None:
        st.image(img, width=320)
        if st.button("🔍 Detect items"):
            with st.spinner("Image analyse ho rahi hai..."):
                try:
                    st.session_state["detected"] = detect_items_from_image(img.getvalue(), img.type or "image/jpeg")
                except GeminiError as e:
                    st.error(str(e))
    if st.session_state.get("detected"):
        st.write("Detected items (edit karke add karein):")
        edited = st.data_editor(st.session_state["detected"], num_rows="dynamic", key="det_editor")
        if st.button("➕ Add all to inventory", type="primary"):
            rows = []
            for d in edited:
                try:
                    rows.append({
                        "name": d["name"], "category": d.get("category", "Other"),
                        "quantity": float(d.get("quantity", 1)), "unit": d.get("unit", "pcs"),
                        "expiry_date": date.today() + timedelta(days=int(d.get("shelf_life_days", 7))),
                    })
                except (KeyError, ValueError, TypeError):
                    continue
            db.add_items_bulk(rows)
            st.session_state["detected"] = None
            st.success(f"{len(rows)} items add ho gaye!")
            st.rerun()

with tab_manage:
    df = inventory_df()
    if df.empty:
        st.info("Abhi koi item nahi hai.")
    else:
        search = st.text_input("🔎 Search")
        view = df[df["name"].str.contains(search, case=False)] if search else df
        st.dataframe(
            view[["id", "name", "category", "quantity", "unit", "expiry_date", "days_left", "status"]],
            hide_index=True,
        )
        st.divider()
        st.subheader("Item par action")
        labels = {f"{r.name} (exp: {r.expiry_date})": r.id for r in df.itertuples()}
        choice = st.selectbox("Item chunein", list(labels))
        item_id = labels[choice]
        a, b, c = st.columns(3)
        if a.button("✅ Consumed"):
            db.close_item(item_id, "consumed")
            st.rerun()
        with b:
            reason = st.selectbox("Waste reason", ["Expired", "Spoiled", "Leftover", "Over-bought", "Other"],
                                  label_visibility="collapsed")
            if st.button("🗑️ Mark as wasted"):
                db.close_item(item_id, "wasted", reason)
                st.rerun()
        if c.button("❌ Delete (no record)"):
            db.delete_item(item_id)
            st.rerun()
