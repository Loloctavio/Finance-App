import os, pandas as pd, plotly.express as px, streamlit as st
from utils import api_get

st.set_page_config(page_title="Finanzas", page_icon="💸", layout="wide")
st.title("💸 Finanzas — Dashboard")

txs = pd.DataFrame(api_get("/transactions"))
if txs.empty:
    st.info("Aún no hay movimientos. Ve a **'Agregar movimiento'**.")
else:
    txs["date"] = pd.to_datetime(txs["date"])
    col1, col2, col3 = st.columns(3)
    total = txs["amount"].sum()
    ingresos = txs[txs["amount"] > 0]["amount"].sum()
    gastos = txs[txs["amount"] < 0]["amount"].sum()
    col1.metric("Balance total", f"${total:,.2f}")
    col2.metric("Ingresos", f"${ingresos:,.2f}")
    col3.metric("Gastos", f"${gastos:,.2f}")

    st.subheader("Tendencia")
    by_day = txs.groupby(txs["date"].dt.to_period("D"))["amount"].sum().reset_index()
    by_day["date"] = by_day["date"].astype(str)
    st.plotly_chart(px.line(by_day, x="date", y="amount", markers=True), use_container_width=True)

    st.subheader("Últimos movimientos")
    st.dataframe(txs[["id","date","description","amount","account_id","category_id"]].sort_values("date", ascending=False))

st.subheader("🏦 Saldos por cuenta")

accounts = api_get("/accounts")
txs = pd.DataFrame(api_get("/transactions"))

df_acc = pd.DataFrame(accounts)
if df_acc.empty:
    st.caption("Aún no tienes cuentas creadas.")
else:
    if not txs.empty:
        txs["amount"] = pd.to_numeric(txs["amount"])
        balances = txs.groupby("account_id")["amount"].sum()
        df_acc["balance"] = df_acc["id"].map(balances).fillna(0.0)
    else:
        df_acc["balance"] = 0.0

    total_cuentas = df_acc["balance"].sum()
    st.metric("Total en cuentas", f"${total_cuentas:,.2f}")

    st.dataframe(
        df_acc[["name", "type", "balance"]]
        .sort_values("balance", ascending=False)
        .rename(columns={"name": "Cuenta", "type": "Tipo", "balance": "Saldo"}),
        use_container_width=True,
    )

    df_plot = df_acc[df_acc["balance"] > 0].copy()

    if df_plot.empty:
        st.info("No hay saldos positivos para graficar la distribución.")
    else:
        fig = px.pie(
            df_plot,
            names="name",
            values="balance",
            hole=0.35,
        )
        fig.update_traces(
            textposition="inside",
            texttemplate="%{label}<br>%{percent:.1%}",
            hovertemplate="<b>%{label}</b><br>Saldo: $%{value:,.2f}<br>%{percent:.1%}<extra></extra>",
        )
        fig.update_layout(
            showlegend=True,
            legend_title_text="Cuenta",
            margin=dict(l=10, r=10, t=10, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)

st.subheader("💳 Tarjetas de crédito")

try:
    cards = api_get("/cards")
except Exception:
    cards = []

if not cards:
    st.caption("Aún no hay tarjetas. Ve a **Tarjetas de crédito** para crear una.")
else:
    for card in cards:
        cid = card["id"]
        summary = api_get(f"/cards/{cid}/summary")

        raw   = float(summary.get("raw_total", 0.0))
        paid  = float(summary.get("paid_allocated", summary.get("paid_total", 0.0)))
        balance = float(summary.get("balance", summary.get("unpaid_total", 0.0)))

        due_total = float(summary.get("due_this_month_total", 0.0))
        due_rem   = float(summary.get("due_this_month_remaining", 0.0))

        progress_overall = 1.0 if raw <= 0 else min(max(paid / raw, 0.0), 1.0)
        progress_month   = 1.0 if due_total <= 0 else min(max((due_total - due_rem) / due_total, 0.0), 1.0)

        with st.container(border=True):
            top = st.columns([2, 1, 1, 1])
            top[0].markdown(
                f"**{card['name']}**"
                + (f" · {card.get('bank','')}" if card.get('bank') else "")
                + f" — corte **{card['cut_day']}**, pago **{card['payment_day']}**"
            )
            top[1].metric("Saldo", f"${balance:,.2f}")
            top[2].metric("Este mes (restante)", f"${due_rem:,.2f}")
            util = summary.get("utilization")
            top[3].metric("Utilización", f"{util:.0%}" if util is not None else "—")

            st.write("**Progreso total**")
            st.progress(int(progress_overall * 100), text=f"{progress_overall:.0%}")

            st.write("**Progreso del mes**")
            st.progress(int(progress_month * 100), text=f"{progress_month:.0%}")

            if summary.get("upcoming"):
                st.caption(f"Siguientes {len(summary['upcoming'])} vencimientos listados en **Tarjetas de crédito**.")

st.subheader("🎯 Objectivos")

goals = api_get("/goals")

if not goals:
    st.info("Aún no hay objetivos.")
else:
    for g in goals:
        with st.container(border=True):
            st.markdown(f"**{g['name']}** — meta ${g['target_amount']:,.2f}" +
                        (f" — vence {g['due_date']}" if g.get("due_date") else ""))
            st.progress(int(g["progress"]*100), text=f"${g['current_amount']:,.2f} / ${g['target_amount']:,.2f}")