#!/usr/bin/env python3
"""
Meme Coin On-Chain Analyzer – Streamlit web app
Mobile-friendly interface for DexScreener data.
"""

from __future__ import annotations

import time
from typing import List

import streamlit as st

from dexscreener_utils import (
    best_pair_for_token,
    extract_metrics,
    get_latest_boosts,
    get_top_boosts,
    search_pairs,
)

st.set_page_config(
    page_title="Meme Analyzer",
    page_icon="🐸",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .metric-card {
        background: #1a1a2e;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.8rem;
        border: 1px solid #2d2d44;
    }
    .stMetric { background: transparent; }
    div[data-testid="stMetricValue"] { font-size: 1.1rem; }
    .big-link a { font-size: 0.95rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🐸 Meme Coin Analyzer")
st.caption("Live DexScreener data · Free · No API key · Research only — most meme coins go to zero")

with st.sidebar:
    st.header("Filters")
    chain = st.selectbox("Chain", ["solana", "base", "ethereum", "bsc", "arbitrum"], index=0)
    min_liq = st.number_input("Min Liquidity (USD)", min_value=0, value=5000, step=1000)
    min_vol = st.number_input("Min 24h Volume (USD)", min_value=0, value=10000, step=5000)
    max_age = st.number_input("Max Age (hours, 0 = any)", min_value=0.0, value=0.0, step=6.0)
    min_buys = st.number_input("Min 24h Buys", min_value=0, value=30, step=10)
    show_boosts = st.checkbox("Show Boosts section", value=True)
    st.markdown("---")
    st.markdown(
        "**Disclaimer**  \n"
        "This is research tooling only. "
        "Cryptocurrency, especially meme coins, involves substantial risk of total loss. "
        "Never risk money you cannot afford to lose."
    )


def passes(m: dict) -> bool:
    if m["liquidity_usd"] < min_liq:
        return False
    if m["volume_h24"] < min_vol:
        return False
    if max_age > 0 and (m["age_hours"] is None or m["age_hours"] > max_age):
        return False
    if m["buys_h24"] < min_buys:
        return False
    return True


def score(m: dict) -> float:
    liq = max(m["liquidity_usd"], 1)
    return (m["volume_h24"] / liq) * 0.5 + (m["buys_h24"] / 100) * 0.3 + (m["price_change_h1"] / 10) * 0.2


def render_card(m: dict, rank: int | None = None):
    header = f"**{m['base_symbol']}** / {m['quote_symbol']}"
    if rank is not None:
        header = f"#{rank}  {header}"
    st.markdown(f"#### {header}")
    cols = st.columns(4)
    cols[0].metric("Price", f"${m['price_usd']:.8g}")
    cols[1].metric("Liquidity", f"${m['liquidity_usd']:,.0f}")
    cols[2].metric("Vol 24h", f"${m['volume_h24']:,.0f}")
    cols[3].metric("Δ 24h", f"{m['price_change_h24']:+.1f}%")

    cols2 = st.columns(4)
    cols2[0].metric("Δ 1h", f"{m['price_change_h1']:+.1f}%")
    cols2[1].metric("Buys 24h", f"{m['buys_h24']}")
    cols2[2].metric("Sells 24h", f"{m['sells_h24']}")
    age = f"{m['age_hours']:.1f}h" if m["age_hours"] is not None else "—"
    cols2[3].metric("Age", age)

    if m.get("market_cap"):
        st.caption(f"MCap ≈ ${m['market_cap']:,.0f} · {m['dex']} · {m['chain']}")
    else:
        st.caption(f"{m['dex']} · {m['chain']}")

    st.markdown(f"[Open on DexScreener ↗]({m['url']})")
    st.markdown("---")


tab1, tab2, tab3 = st.tabs(["🔍 Search", "📋 Token Address", "🚀 Boosts"])

with tab1:
    st.subheader("Search pairs")
    query = st.text_input("Name / symbol / keyword", placeholder="e.g. pepe dog frog ai", key="search_q")
    limit = st.slider("Max results", 5, 30, 12)

    if st.button("Search", type="primary", key="btn_search"):
        if not query.strip():
            st.warning("Enter a search term")
        else:
            with st.spinner("Fetching from DexScreener..."):
                pairs = search_pairs(query.strip())
                time.sleep(0.2)

            candidates = []
            for p in pairs:
                if p.get("chainId") != chain:
                    continue
                m = extract_metrics(p)
                if passes(m):
                    candidates.append(m)

            candidates.sort(key=score, reverse=True)
            st.success(f"Found {len(candidates)} pairs matching filters (showing up to {limit})")

            if not candidates:
                st.info("No pairs passed the current filters. Try lowering Min Liquidity / Volume.")
            for i, m in enumerate(candidates[:limit], 1):
                render_card(m, rank=i)

with tab2:
    st.subheader("Look up by token mint / contract")
    addr = st.text_input("Token address", placeholder="Solana mint or EVM contract", key="addr_in")
    if st.button("Analyze", type="primary", key="btn_addr"):
        if not addr.strip():
            st.warning("Paste a token address")
        else:
            with st.spinner("Looking up best pair..."):
                pair = best_pair_for_token(addr.strip(), chain)
                time.sleep(0.2)
            if not pair:
                st.error("No pairs found for this address on the selected chain.")
            else:
                m = extract_metrics(pair)
                render_card(m)

with tab3:
    if show_boosts:
        st.subheader("DexScreener Boosts (paid promotions)")
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("Latest Boosts"):
                with st.spinner("Loading..."):
                    items = get_latest_boosts()
                if not items:
                    st.info("No data or rate-limited. Try again in a minute.")
                else:
                    for item in items[:20]:
                        chain_id = item.get("chainId", "?")
                        addr = item.get("tokenAddress") or item.get("address", "?")
                        url = item.get("url", "#")
                        amount = item.get("amount") or item.get("totalAmount")
                        st.markdown(f"- **{chain_id}** `{addr[:12]}…`  amount={amount}  [link]({url})")
        with col_b:
            if st.button("Top Boosts"):
                with st.spinner("Loading..."):
                    items = get_top_boosts()
                if not items:
                    st.info("No data or rate-limited. Try again in a minute.")
                else:
                    for item in items[:20]:
                        chain_id = item.get("chainId", "?")
                        addr = item.get("tokenAddress") or item.get("address", "?")
                        url = item.get("url", "#")
                        amount = item.get("amount") or item.get("totalAmount")
                        st.markdown(f"- **{chain_id}** `{addr[:12]}…`  amount={amount}  [link]({url})")
    else:
        st.info("Enable “Show Boosts section” in the sidebar.")

st.markdown("---")
st.caption(
    "Data source: DexScreener public API · Rate limits apply · "
    "Built for research. Not financial advice."
)
