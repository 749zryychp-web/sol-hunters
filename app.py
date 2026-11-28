import streamlit as st
import pandas as pd
from scanner import scan_latest_solana_tokens
from portfolio import init_db, get_positions, open_paper_position, close_paper_position, get_history, portfolio_summary

st.set_page_config(page_title="SOL HUNTER v1.0", page_icon="🎯", layout="wide")
init_db()

st.title("🎯 SOL HUNTER v1.0")
st.caption("Solana token scanner · risk filters · paper trading only · no wallet connection or automatic trading")

with st.sidebar:
    st.header("Scanner settings")
    min_liquidity = st.number_input("Minimum liquidity (USD)", min_value=1000, value=10000, step=1000)
    min_volume = st.number_input("Minimum 24h volume (USD)", min_value=1000, value=20000, step=1000)
    min_age_hours = st.number_input("Minimum token/pair age (hours)", min_value=0, value=2, step=1)
    max_age_days = st.number_input("Maximum pair age (days)", min_value=1, value=7, step=1)
    st.caption("Discovery uses DexScreener's latest token profiles. Coverage is not guaranteed.")
    scan_now = st.button("🔄 Scan latest tokens", type="primary", use_container_width=True)

if "scan_results" not in st.session_state:
    st.session_state.scan_results = []

if scan_now:
    with st.spinner("Fetching latest Solana token profiles and checking pairs…"):
        try:
            st.session_state.scan_results = scan_latest_solana_tokens(
                min_liquidity=float(min_liquidity),
                min_volume=float(min_volume),
                min_age_hours=float(min_age_hours),
                max_age_days=float(max_age_days),
            )
            st.success(f"Scan complete. {len(st.session_state.scan_results)} candidates passed the basic data filters.")
        except Exception as e:
            st.error(f"Scan failed: {e}")

summary = portfolio_summary()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Paper cash", f"${summary['cash']:.2f}")
c2.metric("Open positions", str(summary["open_positions"]))
c3.metric("Realized P/L", f"${summary['realized_pnl']:+.2f}")
c4.metric("Closed trades", str(summary["closed_trades"]))

st.divider()
st.subheader("Scanner results")
if st.session_state.scan_results:
    df = pd.DataFrame(st.session_state.scan_results)
    display_cols = ["symbol", "name", "price_usd", "liquidity_usd", "volume_24h_usd",
                    "price_change_1h", "price_change_24h", "pair_age_hours", "score", "signal", "risk_notes"]
    df = df[[c for c in display_cols if c in df.columns]]
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption("Signals are screening labels, not financial advice. A BUY candidate is not a guarantee of safety or profit.")
else:
    st.info("No scan loaded yet. Press **Scan latest tokens** to fetch live data.")

st.divider()
st.subheader("Paper portfolio")
cash = summary["cash"]
col1, col2 = st.columns(2)
with col1:
    st.markdown("**Open a simulated position**")
    if st.session_state.scan_results:
        options = {f"{x.get('symbol','?')} — {x.get('name','?')} ({x.get('address','')[:8]}…)": x for x in st.session_state.scan_results}
        selected = st.selectbox("Candidate", list(options.keys()))
        chosen = options[selected]
        amount = st.number_input("Simulated investment (USD)", min_value=1.0, max_value=max(1.0, cash), value=min(5.0, max(1.0, cash)), step=1.0)
        if st.button("Open paper position"):
            if chosen["signal"] != "BUY":
                st.warning("This candidate is not marked BUY. You can only paper-trade BUY candidates in this starter version.")
            else:
                try:
                    open_paper_position(chosen, float(amount))
                    st.success("Paper position opened.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    else:
        st.caption("Scan first to select a candidate.")

with col2:
    st.markdown("**Close a simulated position**")
    positions = get_positions()
    if positions:
        labels = {f"{p['symbol']} — {p['amount_usd']:.2f} USD invested (entry ${p['entry_price']:.8g})": p for p in positions}
        selected_pos = st.selectbox("Open position", list(labels.keys()))
        current_price = st.number_input("Current price (USD per token)", min_value=0.0, format="%.12f")
        if st.button("Close paper position"):
            try:
                close_paper_position(labels[selected_pos]["id"], current_price)
                st.success("Paper position closed.")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    else:
        st.caption("No open paper positions.")

st.divider()
st.subheader("Position history")
history = get_history()
if history:
    st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
else:
    st.caption("No closed paper trades yet.")

st.warning("Important: This app does not connect to Fomo, a wallet, or an exchange. It never signs transactions or places real orders. Prices and token metadata can be incomplete or manipulated.")
