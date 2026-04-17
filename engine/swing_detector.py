"""Swing high/low detector for Rolla30."""
from typing import List, Dict, Optional


def detect_swings(candles: List[Dict], lookback: int = 5) -> Dict:
    """Detect swing highs and swing lows.
    
    A swing high is a candle whose high is higher than 'lookback' candles on each side.
    A swing low is a candle whose low is lower than 'lookback' candles on each side.
    Swings are invalidated once price breaks beyond them.
    
    Returns:
        {
            "swing_highs": [{"index": int, "time": int, "price": float}, ...],
            "swing_lows": [{"index": int, "time": int, "price": float}, ...],
        }
    """
    raw_highs = []
    raw_lows = []

    for i in range(lookback, len(candles) - lookback):
        candle = candles[i]
        high = candle["high"]
        low = candle["low"]

        # Check swing high
        is_swing_high = True
        for j in range(1, lookback + 1):
            if candles[i - j]["high"] >= high or candles[i + j]["high"] >= high:
                is_swing_high = False
                break

        if is_swing_high:
            raw_highs.append({
                "index": i,
                "time": candle["time"],
                "price": high,
            })

        # Check swing low
        is_swing_low = True
        for j in range(1, lookback + 1):
            if candles[i - j]["low"] <= low or candles[i + j]["low"] <= low:
                is_swing_low = False
                break

        if is_swing_low:
            raw_lows.append({
                "index": i,
                "time": candle["time"],
                "price": low,
            })

    # Filter out broken swings — only keep unbroken ones
    swing_highs = []
    for sh in raw_highs:
        broken = False
        for i in range(sh["index"] + 1, len(candles)):
            if candles[i]["high"] > sh["price"]:
                broken = True
                break
        if not broken:
            swing_highs.append(sh)

    swing_lows = []
    for sl in raw_lows:
        broken = False
        for i in range(sl["index"] + 1, len(candles)):
            if candles[i]["low"] < sl["price"]:
                broken = True
                break
        if not broken:
            swing_lows.append(sl)

    # Fallback: if too few unbroken swings, keep the 3 most recent raw swings
    if len(swing_highs) < 2 and raw_highs:
        swing_highs = raw_highs[-5:]
    if len(swing_lows) < 2 and raw_lows:
        swing_lows = raw_lows[-5:]

    return {
        "swing_highs": swing_highs,
        "swing_lows": swing_lows,
    }


def get_recent_swings(candles: List[Dict], lookback: int = 5, count: int = 3) -> Dict:
    """Get the most recent swing highs and lows."""
    swings = detect_swings(candles, lookback)
    
    return {
        "swing_highs": swings["swing_highs"][-count:] if swings["swing_highs"] else [],
        "swing_lows": swings["swing_lows"][-count:] if swings["swing_lows"] else [],
        "total_highs": len(swings["swing_highs"]),
        "total_lows": len(swings["swing_lows"]),
    }


def get_major_swings(candles: List[Dict], lookback: int = 10) -> Dict:
    """Get the most significant swings (larger lookback = fewer but more significant swings)."""
    return detect_swings(candles, lookback)
