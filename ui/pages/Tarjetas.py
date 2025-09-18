import pandas as pd
import streamlit as st
from datetime import date
from utils import api_get, api_post, api_delete

st.title("💳 Tarjetas de crédito")

# ---- Lista y alta de tarjetas ----
cards = api_get("/cards")
if not cards:
    st.info("No tienes tarjetas. Crea una:")
with st.expander("➕ Agregar tarjeta"):
    with st.form("new_card"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Nombre", placeholder="BBVA Azul")
        bank = c2.text_input("Banco", placeholder="BBVA")
        c3, c4 = st.columns(2)
        cut_day = c3.number_input("Día de corte", 1, 28, 20)
        pay_day = c4.number_input("Día de pago", 1, 28, 7)
        limit_ = st.number_input("Límite de crédito (opcional)", min_value=0.0, step=100.0)
        submit = st.form_submit_button("Guardar")
    if submit and name:
        api_post("/cards", {
            "name": name, "bank": bank, "cut_day": int(cut_day),
            "payment_day": int(pay_day), "credit_limit": float(limit_ or 0) or None
        })
        st.success("Tarjeta creada ✅")

if cards:
    # selección
    idx = st.selectbox("Selecciona tarjeta", options=[f"#{c['id']} {c['name']} ({c.get('bank','')})" for c in cards])
    current_id = int(idx.split()[0][1:])

    # resumen
    summary = api_get(f"/cards/{current_id}/summary")
    c1, c2, c3 = st.columns(3)
    c1.metric("Saldo total", f"${summary['balance']:,.2f}")
    c2.metric("Vence este mes", f"${summary['due_this_month_remaining']:,.2f}")
    c3.metric("Próximos vencimientos", f"{len(summary['upcoming'])}")

    if summary["upcoming"]:
        st.subheader("Próximos vencimientos")
        st.dataframe(pd.DataFrame(summary["upcoming"]))

    # ---- nueva compra ----
    with st.expander("🛒 Registrar compra"):
        with st.form("new_charge"):
            d1, d2 = st.columns(2)
            pdate = d1.date_input("Fecha de compra", value=date.today())
            desc = d2.text_input("Descripción", placeholder="Super / Laptop / etc.")
            a1, a2, a3 = st.columns(3)
            amount = a1.number_input("Monto total", step=0.01, format="%.2f")
            mode = a2.selectbox("Modo", ["full", "installments"])
            months = a3.number_input("Meses (si MSI)", min_value=1, max_value=36, value=1)
            send = st.form_submit_button("Guardar")
        if send and amount > 0:
            api_post(f"/cards/{current_id}/charges", {
                "purchase_date": pdate.isoformat(),
                "description": desc,
                "total_amount": float(amount),
                "mode": mode,
                "months": int(months if mode == "installments" else 1)
            })
            st.success("Compra registrada ✅")
            st.rerun()


    # ---- registrar pago ----
    with st.expander("💸 Registrar pago"):
        with st.form("new_payment"):
            pd1, pd2 = st.columns(2)
            pdate = pd1.date_input("Fecha de pago", value=date.today())
            pamount = pd2.number_input("Monto pagado", step=0.01, format="%.2f")
            notes = st.text_input("Notas", "")
            sendp = st.form_submit_button("Guardar")
        if sendp and pamount > 0:
            api_post(f"/cards/{current_id}/payments", {
                "payment_date": pdate.isoformat(),
                "amount": float(pamount),
                "notes": notes
            })
            st.success("Pago registrado ✅")
            st.rerun()
    
    with st.expander("🗑️ Eliminar tarjeta"):
        st.warning(
            "Esta acción es **permanente** y borrará todas las compras, mensualidades y pagos ligados a esta tarjeta."
        )
        confirm = st.text_input("Escribe ELIMINAR para confirmar:", "")
        delete_btn = st.button("Eliminar definitivamente")

        if delete_btn:
            if confirm.strip().upper() == "ELIMINAR":
                api_delete(f"/cards/{current_id}")
                st.success("Tarjeta eliminada ✅")
                st.rerun()
            else:
                st.error("Confirma escribiendo ELIMINAR.")
