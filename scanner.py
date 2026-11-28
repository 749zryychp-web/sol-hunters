import requests
from datetime import datetime, timezone

DEX_PROFILES = "https://api.dexscreener.com/token-profiles/latest/v1"
DEX_PAIRS = "https://api.dexscreener.com/token-pairs/v1/solana/{}"
RUGCHECK = "https://api.rugcheck.xyz/v1/tokens/{}/report"
HEADERS = {"User-Agent": "SOL-HUNTER/1.0 (paper-trading research)"}

def _get_json(url, timeout=15):
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.json()

def _num(value, default=0.0):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return default

def _rugcheck(mint):
    """Fail closed: unavailable/unknown security data is not treated as safe."""
    try:
        data = _get_json(RUGCHECK.format(mint), timeout=12)
        risks = data.get("risks") or []
        risk_text = "; ".join(
            str(x.get("name") or x.get("description") or x) for x in risks[:6]
        )
        score = data.get("score")
        # A response with no risk list may still be incomplete; require an explicit report.
        return {"available": True, "score": score, "risks": risk_text, "raw": data}
    except Exception as exc:
        return {"available": False, "score": None, "risks": f"RugCheck unavailable: {type(exc).__name__}", "raw": {}}

def _pair_age_hours(pair):
    created = pair.get("pairCreatedAt")
    if not created:
        return None
    try:
        dt = datetime.fromtimestamp(float(created) / 1000, tz=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 3600)
    except Exception:
        return None

def _score(pair, liquidity, volume, change1h, change24h, rug):
    score = 0
    notes = []

    # Momentum and activity are only weak signals; not predictive by themselves.
    if volume >= 50000:
        score += 12
    elif volume >= 20000:
        score += 8
    else:
        notes.append("Low 24h volume")

    if liquidity >= 50000:
        score += 15
    elif liquidity >= 10000:
        score += 10
    else:
        notes.append("Low liquidity")

    if change1h > 0 and change24h > 0:
        score += 15
    elif change24h > 0:
        score += 8
    else:
        notes.append("Weak/negative momentum")

    txns = pair.get("txns") or {}
    h1 = txns.get("h1") or {}
    buys, sells = _num(h1.get("buys")), _num(h1.get("sells"))
    if buys + sells >= 20 and buys > sells:
        score += 10
    else:
        notes.append("No strong 1h buy pressure")

    if rug["available"]:
        risks = (rug.get("risks") or "").lower()
        if not risks:
            score += 15
        else:
            notes.append("RugCheck reported risks: " + rug["risks"][:180])
    else:
        notes.append("Security check unavailable")

    # Hard blocks: missing security result, extremely low liquidity, or reported risk.
    hard_block = (
        not rug["available"]
        or liquidity < 10000
        or bool(rug.get("risks"))
    )
    if hard_block:
        signal = "NO TRADE"
    elif score >= 80:
        signal = "BUY"
    elif score >= 65:
        signal = "WAIT"
    else:
        signal = "NO TRADE"

    return score, signal, notes

def scan_latest_solana_tokens(min_liquidity=10000, min_volume=20000,
                              min_age_hours=2, max_age_days=7, max_profiles=30):
    profiles = _get_json(DEX_PROFILES)
    if not isinstance(profiles, list):
        raise RuntimeError("Unexpected DexScreener token-profile response.")

    results = []
    seen = set()
    for profile in profiles:
        if profile.get("chainId") != "solana":
            continue
        mint = profile.get("tokenAddress")
        if not mint or mint in seen:
            continue
        seen.add(mint)

        try:
            pairs = _get_json(DEX_PAIRS.format(mint))
        except Exception:
            continue
        if not isinstance(pairs, list) or not pairs:
            continue

        # Use the most liquid pair to reduce duplicate/low-quality pool selection.
        pairs.sort(key=lambda p: _num((p.get("liquidity") or {}).get("usd")), reverse=True)
        pair = pairs[0]
        liquidity = _num((pair.get("liquidity") or {}).get("usd"))
        volume = _num((pair.get("volume") or {}).get("h24"))
        age = _pair_age_hours(pair)
        if age is None or age < min_age_hours or age > max_age_days * 24:
            continue
        if liquidity < min_liquidity or volume < min_volume:
            continue

        base = pair.get("baseToken") or {}
        price = _num(pair.get("priceUsd"))
        change = pair.get("priceChange") or {}
        change1h = _num(change.get("h1"))
        change24h = _num(change.get("h24"))
        rug = _rugcheck(mint)
        score, signal, notes = _score(pair, liquidity, volume, change1h, change24h, rug)

        results.append({
            "symbol": base.get("symbol", "UNKNOWN"),
            "name": base.get("name", "Unknown"),
            "address": mint,
            "price_usd": price,
            "liquidity_usd": round(liquidity, 2),
            "volume_24h_usd": round(volume, 2),
            "price_change_1h": round(change1h, 2),
            "price_change_24h": round(change24h, 2),
            "pair_age_hours": round(age, 1),
            "score": score,
            "signal": signal,
            "risk_notes": " | ".join(notes) if notes else "No obvious flags from available checks",
            "pair_url": pair.get("url", ""),
            "rugcheck_available": rug["available"],
        })
        if len(results) >= max_profiles:
            break

    results.sort(key=lambda x: (x["signal"] == "BUY", x["score"]), reverse=True)
    return results
