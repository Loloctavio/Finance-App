import pandas as pd
import streamlit as st
from datetime import date
from utils import api_get, api_post, api_delete

st.title("🔁 Transferencias")

accts = api_get("/accounts")
if not accts:
    st.info("Crea cuentas primero en **Catálogos**.")
else:
    with st.form("new_transfer"):
        d1, d2 = st.columns(2)
        tdate = d1.date_input("Fecha", value=date.today())
        amount = d2.number_input("Monto", min_value=0.01, step=0.01, format="%.2f")
        c1, c2 = st.columns(2)
        from_label = c1.selectbox("Desde", options=[f"#{a['id']} {a['name']}" for a in accts])
        to_label   = c2.selectbox("Hacia", options=[f"#{a['id']} {a['name']}" for a in accts])
        desc = st.text_input("Descripción", "")
        send = st.form_submit_button("Guardar")

    if send:
        from_id = int(from_label.split()[0][1:])
        to_id   = int(to_label.split()[0][1:])
        if from_id == to_id:
            st.error("Elige cuentas distintas.")
        else:
            api_post("/transfers", {
                "date": tdate.isoformat(),
                "from_account_id": from_id,
                "to_account_id": to_id,
                "amount": float(amount),
                "description": desc
            })
            st.success("Transferencia registrada ✅"); st.rerun()

    trs = api_get("/transfers?limit=50")
    if trs:
        df = pd.DataFrame(trs)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date", ascending=False)
        st.subheader("Últimas transferencias")
        st.dataframe(df[["id","date","from_account_name","to_account_name","amount","description"]], use_container_width=True)
        for row in df.itertuples(index=False):
            if st.button(f"🗑️ Borrar #{row.id}", key=f"del_tr_{row.id}"):
                api_delete(f"/transfers/{int(row.id)}")
                st.success("Eliminada ✅"); st.rerun()
