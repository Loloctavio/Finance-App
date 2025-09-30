import pandas as pd
import streamlit as st
from datetime import date
from utils import api_get, api_post, api_delete

st.title("🎯 Objetivos")

with st.expander("➕ Crear objetivo"):
    with st.form("new_goal"):
        c1, c2 = st.columns([3,1])
        name = c1.text_input("Nombre", placeholder="Fondo de emergencia")
        target = c2.number_input("Meta ($)", min_value=0.01, step=100.0)
        c3, c4 = st.columns(2)
        due = c3.date_input("Fecha objetivo (opcional)", value=None)
        desc = c4.text_input("Descripción", "")
        save = st.form_submit_button("Guardar")
    if save and name and target > 0:
        payload = {"name": name, "target_amount": float(target)}
        if due: payload["due_date"] = due.isoformat()
        if desc: payload["description"] = desc
        api_post("/goals", payload)
        st.success("Objetivo creado ✅"); st.rerun()

goals = api_get("/goals")
accts = api_get("/accounts")

if not goals:
    st.info("Aún no hay objetivos.")
else:
    for g in goals:
        with st.container(border=True):
            st.markdown(f"**{g['name']}** — meta ${g['target_amount']:,.2f}" +
                        (f" — vence {g['due_date']}" if g.get("due_date") else ""))
            st.progress(int(g["progress"]*100), text=f"${g['current_amount']:,.2f} / ${g['target_amount']:,.2f}")

            col1, col2, col3 = st.columns([4,4,2])

            with col1.expander("➕ Aportar"):
                with st.form(f"contrib_{g['id']}"):
                    acc_from = st.selectbox("Desde cuenta", [f"#{a['id']} {a['name']}" for a in accts], key=f"from_{g['id']}")
                    amt = st.number_input("Monto", min_value=0.01, step=0.01, format="%.2f", key=f"amt_{g['id']}")
                    dte = st.date_input("Fecha", value=date.today(), key=f"date_{g['id']}")
                    note = st.text_input("Notas", key=f"note_{g['id']}")
                    submit = st.form_submit_button("Guardar")
                if submit:
                    from_id = int(acc_from.split()[0][1:])
                    api_post(f"/goals/{g['id']}/contribute", {
                        "date": dte.isoformat(),
                        "from_account_id": from_id,
                        "amount": float(amt),
                        "description": note
                    })
                    st.success("Aportación registrada ✅"); st.rerun()

            with col2.expander("➖ Retirar"):
                with st.form(f"withdraw_{g['id']}"):
                    acc_to = st.selectbox("Hacia cuenta", [f"#{a['id']} {a['name']}" for a in accts], key=f"to_{g['id']}")
                    amt2 = st.number_input("Monto", min_value=0.01, step=0.01, format="%.2f", key=f"amtw_{g['id']}")
                    dte2 = st.date_input("Fecha", value=date.today(), key=f"datew_{g['id']}")
                    note2 = st.text_input("Notas", key=f"notew_{g['id']}")
                    submit2 = st.form_submit_button("Guardar")
                if submit2:
                    to_id = int(acc_to.split()[0][1:])
                    api_post(f"/goals/{g['id']}/withdraw", {
                        "date": dte2.isoformat(),
                        "to_account_id": to_id,
                        "amount": float(amt2),
                        "description": note2
                    })
                    st.success("Retiro registrado ✅"); st.rerun()

            if col3.button("🗑️ Borrar", key=f"del_goal_{g['id']}"):
                try:
                    api_delete(f"/goals/{g['id']}")
                    st.success("Objetivo eliminado ✅"); st.rerun()
                except Exception as e:
                    st.error("No se pudo eliminar (¿saldo distinto de cero?)")
