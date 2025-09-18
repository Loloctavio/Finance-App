import streamlit as st, pandas as pd, plotly.express as px
from utils import api_get

st.title("📊 Reportes")

txs = pd.DataFrame(api_get("/transactions"))
if txs.empty:
    st.info("No hay datos aún.")
else:
    txs["date"] = pd.to_datetime(txs["date"])
    month = st.selectbox("Mes", sorted(txs["date"].dt.to_period("M").astype(str).unique()))
    dfm = txs[txs["date"].dt.to_period("M").astype(str) == month].copy()
    st.write(f"Registros en {month}: {len(dfm)}")

    st.subheader("Distribución por categoría")
    fig = px.histogram(dfm, x="category_id", y="amount", histfunc="sum")
    st.plotly_chart(fig, use_container_width=True)

