import streamlit as st, pandas as pd
from utils import api_get, api_delete

st.title("📄 Movimientos")

txs = pd.DataFrame(api_get("/transactions"))
if txs.empty:
    st.info("Sin movimientos.")
else:
    st.dataframe(txs)
    del_id = st.number_input("ID a borrar", min_value=0, step=1)
    if st.button("Borrar"):
        if del_id > 0:
            api_delete(f"/transactions/{del_id}")
            st.success("Borrado.")
        else:
            st.warning("Ingresa un ID válido.")

