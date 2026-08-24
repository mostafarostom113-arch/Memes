#!/usr/bin/env python3
"""
DexScreener API helpers for meme-coin / on-chain pair analysis.
Free, no API key required.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import requests

BASE_URL = "https://api.dexscreener.com"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "meme-analysis-scripts/1.0"})


def _get(path: str, params: Optional[Dict] = None, retries: int = 3) -> Any:
    url = f"{BASE_URL}{path}"
    for attempt in range(retries):
        try:
            resp = SESSION.get(url, params=params, timeout=15)
            if resp.status_code == 429:
                wait = 2 ** attempt
                print(f"Rate limited. Sleeping {wait}s...")
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(1)
    return None


def search_pairs(query: str) -> List[Dict]:
    data = _get("/latest/dex/search", params={"q": query})
    if not data:
        return []
    return data.get("pairs") or []


def get_pairs_by_token(token_address: str, chain: str = "solana") -> List[Dict]:
    data = _get(f"/tokens/v1/{chain}/{token_address}")
    if not data:
        return []
    if isinstance(data, list):
        return data
    return data.get("pairs") or []


def get_token_pairs_legacy(token_address: str) -> List[Dict]:
    data = _get(f"/latest/dex/tokens/{token_address}")
    if not data:
        return []
    return data.get("pairs") or []


def get_pair(chain_id: str, pair_address: str) -> Optional[Dict]:
    data = _get(f"/latest/dex/pairs/{chain_id}/{pair_address}")
    if not data:
        return None
    pairs = data.get("pairs") or []
    return pairs[0] if pairs else None


def get_latest_boosts() -> List[Dict]:
    data = _get("/token-boosts/latest/v1")
    return data if isinstance(data, list) else []


def get_top_boosts() -> List[Dict]:
    data = _get("/token-boosts/top/v1")
    return data if isinstance(data, list) else []


def best_pair_for_token(token_address: str, chain: str = "solana") -> Optional[Dict]:
    pairs = get_pairs_by_token(token_address, chain)
    if not pairs:
        pairs = [p for p in get_token_pairs_legacy(token_address) if p.get("chainId") == chain]
    if not pairs:
        return None
    return max(pairs, key=lambda p: (p.get("liquidity") or {}).get("usd") or 0)


def extract_metrics(pair: Dict) -> Dict[str, Any]:
    base = pair.get("baseToken") or {}
    quote = pair.get("quoteToken") or {}
    liq = pair.get("liquidity") or {}
    vol = pair.get("volume") or {}
    change = pair.get("priceChange") or {}
    txns = pair.get("txns") or {}
    h24 = txns.get("h24") or {}

    created = pair.get("pairCreatedAt")
    age_hours = None
    if created:
        age_hours = (time.time() * 1000 - created) / (1000 * 3600)

    return {
        "chain": pair.get("chainId"),
        "dex": pair.get("dexId"),
        "pair_address": pair.get("pairAddress"),
        "url": pair.get("url"),
        "base_symbol": base.get("symbol"),
        "base_address": base.get("address"),
        "base_name": base.get("name"),
        "quote_symbol": quote.get("symbol"),
        "price_usd": float(pair.get("priceUsd") or 0),
        "liquidity_usd": float(liq.get("usd") or 0),
        "volume_h24": float(vol.get("h24") or 0),
        "volume_h1": float(vol.get("h1") or 0),
        "volume_m5": float(vol.get("m5") or 0),
        "price_change_h24": float(change.get("h24") or 0),
        "price_change_h1": float(change.get("h1") or 0),
        "price_change_m5": float(change.get("m5") or 0),
        "buys_h24": h24.get("buys") or 0,
        "sells_h24": h24.get("sells") or 0,
        "fdv": pair.get("fdv"),
        "market_cap": pair.get("marketCap"),
        "pair_created_at": created,
        "age_hours": round(age_hours, 2) if age_hours is not None else None,
        "labels": pair.get("labels") or [],
    }
