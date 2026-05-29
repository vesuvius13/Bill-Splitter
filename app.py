"""Bill splitter — Streamlit app.

Run:
    ollama pull qwen2.5vl:7b
    streamlit run app.py
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from ocr import DEFAULT_MODEL, parse_bill
from splitter import Item, compute_split

st.set_page_config(page_title="Bill Splitter", layout="wide")
st.title("🧾 Bill Splitter")

# ---------- session state ----------
ss = st.session_state
ss.setdefault("parsed", None)        # raw dict from OCR
ss.setdefault("bill_items", [])      # list[dict] editable rows (avoid `items` — collides with dict method)
ss.setdefault("people", [])          # list[str]
ss.setdefault("extras", 0.0)
ss.setdefault("currency", "")

# ---------- sidebar ----------
with st.sidebar:
    st.header("Settings")
    model = st.text_input("Ollama VLM model", value=DEFAULT_MODEL,
                          help="Pull first: `ollama pull qwen2.5vl:7b`")
    st.divider()
    st.header("People")
    people_text = st.text_area(
        "One name per line",
        value="\n".join(ss.people) if ss.people else "Sagar\nAlex\nPriya",
        height=160,
    )
    ss.people = [p.strip() for p in people_text.splitlines() if p.strip()]
    st.caption(f"{len(ss.people)} people")

# ---------- step 1: upload & parse ----------
st.subheader("1. Upload bill")
uploaded = st.file_uploader("Photo or scan of the bill", type=["jpg", "jpeg", "png", "webp"])

col1, col2 = st.columns([1, 2])
if uploaded:
    with col1:
        st.image(uploaded, caption="Uploaded bill", use_container_width=True)
    with col2:
        if st.button("🔍 Parse bill with VLM", type="primary"):
            with tempfile.NamedTemporaryFile(suffix=Path(uploaded.name).suffix, delete=False) as tmp:
                tmp.write(uploaded.getvalue())
                tmp_path = tmp.name
            with st.spinner(f"Running {model}…"):
                try:
                    ss.parsed = parse_bill(tmp_path, model=model)
                except Exception as e:
                    st.error(f"Parse failed: {e}")
                    ss.parsed = None
            if ss.parsed:
                rows = []
                for it in ss.parsed.get("items", []):
                    qty = int(it.get("qty") or 1)
                    unit = float(it.get("unit_price") or it.get("price") or 0.0)
                    rows.append({
                        "name": it.get("name", ""),
                        "qty": qty,
                        "unit_price": unit,
                        "line_total": round(qty * unit, 2),
                        "category": it.get("category", "food"),
                    })
                ss.bill_items = rows
                ss.extras = float(
                    ss.parsed.get("taxes_and_charges")
                    or sum(float(ss.parsed.get(k) or 0.0) for k in ("tax", "service_charge", "tip"))
                    or 0.0
                )
                ss.currency = ss.parsed.get("currency") or ""
                st.success(f"Extracted {len(ss.bill_items)} items.")

# ---------- step 2: review items ----------
if ss.bill_items:
    st.subheader("2. Review items")
    st.caption("Edit names, prices, qty or category. Add/remove rows as needed.")
    df = pd.DataFrame(ss.bill_items, columns=["name", "qty", "unit_price", "line_total", "category"])
    edited_df = st.data_editor(
        df,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "name": st.column_config.TextColumn("Item", required=True),
            "qty": st.column_config.NumberColumn("Qty", min_value=1, step=1),
            "unit_price": st.column_config.NumberColumn("Unit price", min_value=0.0, step=0.5, format="%.2f"),
            "line_total": st.column_config.NumberColumn(
                "Line total", min_value=0.0, step=0.5, format="%.2f",
                help="Auto = qty × unit price. Override if the bill shows a different total.",
            ),
            "category": st.column_config.SelectboxColumn("Category", options=["food", "drink"], required=True),
        },
        key="items_editor",
    )
    edited = edited_df.to_dict("records")
    for row in edited:
        qty = int(row.get("qty") or 1)
        unit = float(row.get("unit_price") or 0.0)
        if not row.get("line_total"):
            row["line_total"] = round(qty * unit, 2)
    ss.bill_items = edited

    ss.extras = st.number_input(
        "Tax + service + tip (combined, distributed proportionally)",
        min_value=0.0, value=float(ss.extras), step=0.5, format="%.2f",
    )

# ---------- step 3: split rules ----------
if ss.bill_items and ss.people:
    st.subheader("3. How to split")
    equal_all = st.checkbox("Split everything equally among all people", value=False)

    if equal_all:
        food_mode = drink_mode = "equal"
    else:
        c1, c2 = st.columns(2)
        with c1:
            food_mode = st.radio("🍽️ Food", ["equal", "individual"], horizontal=True)
        with c2:
            drink_mode = st.radio("🍷 Drinks", ["equal", "individual"], horizontal=True)

    # per-item assignment only where needed
    item_objs: list[Item] = []
    needs_assignment = (food_mode == "individual") or (drink_mode == "individual")
    if needs_assignment:
        st.markdown("**Assign individual items** — leave empty to fall back to equal split for that row.")
    for idx, row in enumerate(ss.bill_items):
        cat = row.get("category", "food")
        mode = food_mode if cat == "food" else drink_mode
        qty = int(row.get("qty") or 1)
        line_total = float(row.get("line_total") or 0.0)
        unit_price = line_total / qty if qty else 0.0
        assignees: list[str] = []
        unit_allocations: dict[str, float] = {}

        if mode == "individual":
            label = f"**{row['name']}**  ·  qty {qty}  ·  {ss.currency}{line_total:.2f}"
            if qty > 1:
                st.markdown(label)
                cols_alloc = st.columns(len(ss.people))
                running = 0.0
                for i, person in enumerate(ss.people):
                    n = cols_alloc[i].number_input(
                        person, min_value=0, max_value=qty, value=0, step=1,
                        key=f"alloc_{idx}_{person}",
                    )
                    if n > 0:
                        unit_allocations[person] = float(n)
                    running += n
                remaining = qty - running
                if remaining > 0:
                    st.caption(f"⚠️ {remaining} of {qty} unallocated → will be split equally among everyone.")
                elif remaining < 0:
                    st.caption(f"⚠️ Over-allocated by {-remaining}. Reduce someone's count.")
            else:
                assignees = st.multiselect(
                    f"{row['name']}  ·  {ss.currency}{line_total:.2f}",
                    options=ss.people,
                    key=f"assign_{idx}",
                )

        item_objs.append(Item(
            name=row["name"], price=line_total,
            category=cat, qty=qty,
            assignees=assignees, unit_allocations=unit_allocations,
        ))

    # ---------- step 4: result ----------
    st.subheader("4. Each person owes")
    totals = compute_split(item_objs, ss.people, food_mode, drink_mode, extras=ss.extras)
    grand = sum(totals.values())

    cols = st.columns(min(len(ss.people), 4) or 1)
    for i, (person, amt) in enumerate(totals.items()):
        cols[i % len(cols)].metric(person, f"{ss.currency}{amt:.2f}")

    st.caption(f"Total: {ss.currency}{grand:.2f}  ·  Items: {sum(i.price for i in item_objs):.2f}  ·  Extras: {ss.extras:.2f}")
