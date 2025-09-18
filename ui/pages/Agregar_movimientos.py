import streamlit as st
from datetime import date
from utils import api_get, api_post

st.title("📥 Agregar movimiento")

accounts = api_get("/accounts")
categories = api_get("/categories")

with st.form("add_tx"):
    c1, c2 = st.columns(2)
    tx_date = c1.date_input("Fecha", value=date.today())
    amount = c2.number_input("Monto (+ingreso, -gasto)", step=0.01, format="%.2f")
    description = st.text_input("Descripción", "")
    acc_opt = {f"{a['name']} (#{a['id']})": a["id"] for a in accounts}
    cat_opt = {f"{c['name']} [{c['kind']}] (#{c['id']})": c["id"] for c in categories}
    c3, c4 = st.columns(2)
    account_id = c3.selectbox("Cuenta", options=list(acc_opt.keys()))
    category_id = c4.selectbox("Categoría", options=list(cat_opt.keys()))
    submitted = st.form_submit_button("Guardar")

    if submitted:
        payload = {
            "date": tx_date.isoformat(),
            "amount": amount,
            "description": description,
            "account_id": acc_opt[account_id],
            "category_id": cat_opt[category_id],
        }
        api_post("/transactions", payload)
        st.success("Movimiento guardado ✅")
        st.balloons()

