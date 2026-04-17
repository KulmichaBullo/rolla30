"""Fibonacci analysis engine for Rolla30."""
from typing import List, Dict, Optional, Tuple
import math

# Standard fib levels
FIB_RETRACEMENT = [0.0, 0.236, 0.382, 0.5, 0.618, 0.786, 0.886, 1.0]
FIB_EXTENSION = [-0.27, -0.418, -0.618, -1.0]


def calculate_fib_levels(swing_high: float, swing_low: float, is_uptrend: bool = True) -> Dict:
    """Calculate Fibonacci retracement and extension levels.
    
    Args:
        swing_high: The swing high price
        swing_low: The swing low price
        is_uptrend: True if the move is upward (low to high)
    
    Returns:
        Dict with retracement and extension levels
    """
    diff = swing_high - swing_low
    levels = {}

    if is_uptrend:
        # Retracement levels (from high down)
        for fib in FIB_RETRACEMENT:
            level = swing_high - (diff * fib)
            levels[f"{fib:.3f}"] = round(level, 2)
        
        # Extension levels (beyond the high)
        for fib in FIB_EXTENSION:
            level = swing_high - (diff * fib)
            levels[f"{fib:.3f}"] = round(level, 2)
    else:
        # Downtrend: retracement from low up
        for fib in FIB_RETRACEMENT:
            level = swing_low + (diff * fib)
            levels[f"{fib:.3f}"] = round(level, 2)
        
        for fib in FIB_EXTENSION:
            level = swing_low + (diff * fib)
            levels[f"{fib:.3f}"] = round(level, 2)

    return {
        "swing_high": swing_high,
        "swing_low": swing_low,
        "diff": round(diff, 2),
        "is_uptrend": is_uptrend,
        "levels": levels,
    }


def find_fib_confluence(fib1: Dict, fib2: Dict, tolerance_pct: float = 0.1) -> List[Dict]:
    """Find where two sets of fib levels overlap (confluence zones).
    
    Args:
        fib1: First fib calculation result
        fib2: Second fib calculation result
        tolerance_pct: How close levels need to be to count as confluence (0.1%)
    
    Returns:
        List of confluence zones with the levels that overlap
    """
    confluences = []

    for label1, price1 in fib1["levels"].items():
        for label2, price2 in fib2["levels"].items():
            diff_pct = abs(price1 - price2) / price1 * 100
            if diff_pct <= tolerance_pct:
                confluences.append({
                    "price": round((price1 + price2) / 2, 2),
                    "level1": label1,
                    "level2": label2,
                    "price1": price1,
                    "price2": price2,
                    "diff_pct": round(diff_pct, 4),
                    "strength": _confluence_strength(label1, label2),
                })

    # Sort by strength (stronger confluences first)
    confluences.sort(key=lambda x: x["strength"], reverse=True)
    return confluences


def _confluence_strength(label1: str, label2: str) -> int:
    """Score confluence strength. Key fib levels = higher score."""
    key_levels = {"0.618": 5, "0.786": 5, "0.500": 4, "0.382": 3, "-0.270": 4, "-0.618": 4}
    
    # Normalize labels
    l1 = label1.replace(".000", ".0").replace("0.", "0.")
    l2 = label2.replace(".000", ".0").replace("0.", "0.")
    
    score = 0
    for key, val in key_levels.items():
        if key in l1:
            score += val
        if key in l2:
            score += val
    
    return score


def analyze_timeframe(candles: List[Dict], lookback: int = 10) -> Dict:
    """Full fib analysis for a timeframe.
    
    Returns the most recent swing pair fib levels and any confluence from
    combining the most recent two swing pairs.
    """
    from engine.swing_detector import detect_swings
    
    swings = detect_swings(candles, lookback)
    
    if not swings["swing_highs"] or not swings["swing_lows"]:
        return {"error": "Not enough swing points detected"}
    
    # Get the most recent swing high and low
    last_sh = swings["swing_highs"][-1]
    last_sl = swings["swing_lows"][-1]
    
    # Determine trend direction
    is_uptrend = last_sh["index"] > last_sl["index"]
    
    # Calculate fib from most recent swing pair
    if is_uptrend:
        fib_main = calculate_fib_levels(last_sh["price"], last_sl["price"], True)
    else:
        fib_main = calculate_fib_levels(last_sh["price"], last_sl["price"], False)
    
    # If we have a second swing pair, calculate confluence
    confluences = []
    fib_secondary = None
    
    if len(swings["swing_highs"]) >= 2 and len(swings["swing_lows"]) >= 2:
        prev_sh = swings["swing_highs"][-2]
        prev_sl = swings["swing_lows"][-2]
        prev_uptrend = prev_sh["index"] > prev_sl["index"]
        
        if prev_uptrend:
            fib_secondary = calculate_fib_levels(prev_sh["price"], prev_sl["price"], True)
        else:
            fib_secondary = calculate_fib_levels(prev_sh["price"], prev_sl["price"], False)
        
        confluences = find_fib_confluence(fib_main, fib_secondary)
    
    # Get current price
    current_price = candles[-1]["close"]
    
    # Find nearest fib levels to current price
    nearest_levels = _find_nearest_levels(current_price, fib_main["levels"])
    
    return {
        "current_price": current_price,
        "trend": "up" if is_uptrend else "down",
        "fib_main": fib_main,
        "fib_secondary": fib_secondary,
        "confluences": confluences,
        "nearest_levels": nearest_levels,
        "swing_highs": swings["swing_highs"][-5:],
        "swing_lows": swings["swing_lows"][-5:],
    }


def _find_nearest_levels(price: float, levels: Dict[str, float], count: int = 3) -> List[Dict]:
    """Find the fib levels nearest to the current price."""
    distances = []
    for label, level_price in levels.items():
        distances.append({
            "label": label,
            "price": level_price,
            "distance": abs(price - level_price),
            "distance_pct": round(abs(price - level_price) / price * 100, 3),
            "above": price > level_price,
        })
    
    distances.sort(key=lambda x: x["distance"])
    return distances[:count]
