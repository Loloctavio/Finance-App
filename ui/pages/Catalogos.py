import requests
import pandas as pd
import streamlit as st
from utils import api_get, api_post, api_delete

st.title("⚙️ Catálogos")

# ----------------- Categorías -----------------
st.header("Categorías (Income / Expense)")
with st.expander("➕ Agregar categoría", expanded=False):
    with st.form("new_category"):
        c1, c2 = st.columns([3, 1])
        name = c1.text_input("Nombre", placeholder="Comida / Sueldo / ...")
        kind = c2.selectbox("Tipo", ["expense", "income"])
        submit_cat = st.form_submit_button("Guardar")
    if submit_cat and name.strip():
        try:
            api_post("/categories", {"name": name.strip(), "kind": kind})
            st.success("Categoría creada ✅"); st.rerun()
        except requests.HTTPError as e:
            st.error(f"No se pudo crear: {getattr(e.response, 'text', e)}")

cats = api_get("/categories")
if cats:
    st.subheader("Lista")
    df_cats = pd.DataFrame(cats)[["id","name","kind"]].sort_values(by=["kind","name"])
    st.dataframe(df_cats, use_container_width=True)
    st.caption("Para borrar, usa el botón junto a cada fila:")

    for row in df_cats.itertuples(index=False):
        col1, col2, col3, col4 = st.columns([5,2,2,2])
        col1.write(f"#{row.id} — **{row.name}** [{row.kind}]")
        if col4.button("🗑️ Eliminar", key=f"del_cat_{row.id}"):
            try:
                api_delete(f"/categories/{int(row.id)}")
                st.success("Eliminada ✅"); st.rerun()
            except requests.HTTPError as e:
                msg = None
                try:
                    msg = e.response.json().get("detail")
                except Exception:
                    msg = getattr(e.response, "text", str(e))
                st.error(f"No se pudo eliminar: {msg}")
else:
    st.info("Aún no hay categorías.")

st.divider()

# ----------------- Cuentas -----------------
st.header("Cuentas (tipo libre)")
with st.expander("➕ Agregar cuenta", expanded=False):
    with st.form("new_account"):
        c1, c2 = st.columns([3, 2])
        name = c1.text_input("Nombre", placeholder="Banco / Efectivo / Tarjeta Crédito ...")
        acc_type = c2.text_input("Tipo", placeholder="bank / cash / credit / wallet ...")
        submit_acc = st.form_submit_button("Guardar")
    if submit_acc and name.strip():
        try:
            api_post("/accounts", {"name": name.strip(), "type": (acc_type or 'cash').strip()})
            st.success("Cuenta creada ✅"); st.rerun()
        except requests.HTTPError as e:
            st.error(f"No se pudo crear: {getattr(e.response, 'text', e)}")

accts = api_get("/accounts")
if accts:
    st.subheader("Lista")
    df_accs = pd.DataFrame(accts)[["id","name","type"]].sort_values(by=["type","name"])
    st.dataframe(df_accs, use_container_width=True)

    for row in df_accs.itertuples(index=False):
        col1, col2, col3 = st.columns([6,3,2])
        col1.write(f"#{row.id} — **{row.name}** ({row.type})")
        if col3.button("🗑️ Eliminar", key=f"del_acc_{row.id}"):
            try:
                api_delete(f"/accounts/{int(row.id)}")
                st.success("Eliminada ✅"); st.rerun()
            except requests.HTTPError as e:
                msg = None
                try:
                    msg = e.response.json().get("detail")
                except Exception:
                    msg = getattr(e.response, "text", str(e))
                st.error(f"No se pudo eliminar: {msg}")
else:
    st.info("Aún no hay cuentas.")
