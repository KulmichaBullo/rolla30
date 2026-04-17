"""Heikin Ashi trend detector for Rolla30."""
from typing import List, Dict


def to_heikin_ashi(candles: List[Dict]) -> List[Dict]:
    """Convert regular OHLCV candles to Heikin Ashi candles."""
    ha_candles = []
    
    for i, c in enumerate(candles):
        ha_close = (c["open"] + c["high"] + c["low"] + c["close"]) / 4
        
        if i == 0:
            ha_open = (c["open"] + c["close"]) / 2
        else:
            ha_open = (ha_candles[i - 1]["open"] + ha_candles[i - 1]["close"]) / 2
        
        ha_high = max(c["high"], ha_open, ha_close)
        ha_low = min(c["low"], ha_open, ha_close)
        
        ha_candles.append({
            "time": c["time"],
            "open": ha_open,
            "high": ha_high,
            "low": ha_low,
            "close": ha_close,
            "volume": c.get("volume", 0),
        })
    
    return ha_candles


def detect_ha_trend(candles: List[Dict], lookback: int = 6) -> Dict:
    """Detect trend using Heikin Ashi candle patterns.
    
    Rules:
    - Strong UP: consecutive green HA candles with no lower shadow (close == low)
    - UP: mostly green HA candles, higher closes
    - Strong DOWN: consecutive red HA candles with no upper shadow (close == high)
    - DOWN: mostly red HA candles, lower closes
    - RANGING: mixed colors, small bodies, both shadows present
    
    Returns:
        {
            "trend": "strong_up" | "up" | "ranging" | "down" | "strong_down",
            "strength": 0-100,
            "green_count": int,
            "red_count": int,
            "ha_candles": list (for chart rendering if needed),
        }
    """
    ha = to_heikin_ashi(candles)
    if len(ha) < lookback:
        return {"trend": "ranging", "strength": 0, "green_count": 0, "red_count": 0, "ha_candles": ha}
    
    recent = ha[-lookback:]
    
    green_count = 0
    red_count = 0
    no_lower_shadow_count = 0  # strong bullish
    no_upper_shadow_count = 0  # strong bearish
    body_sizes = []
    
    for c in recent:
        body = abs(c["close"] - c["open"])
        full_range = c["high"] - c["low"]
        body_sizes.append(body)
        
        if c["close"] >= c["open"]:
            green_count += 1
            # No lower shadow = close is at the low (strong bullish)
            if abs(c["close"] - c["low"]) < full_range * 0.05:
                no_lower_shadow_count += 1
        else:
            red_count += 1
            # No upper shadow = close is at the high (strong bearish)
            if abs(c["close"] - c["high"]) < full_range * 0.05:
                no_upper_shadow_count += 1
    
    avg_body = sum(body_sizes) / len(body_sizes) if body_sizes else 0
    
    # Determine trend
    if green_count == lookback and no_lower_shadow_count >= lookback - 1:
        trend = "strong_up"
        strength = 90 + min(10, no_lower_shadow_count * 2)
    elif green_count >= lookback * 0.75:
        trend = "up"
        strength = 50 + int((green_count / lookback) * 30)
    elif red_count == lookback and no_upper_shadow_count >= lookback - 1:
        trend = "strong_down"
        strength = 90 + min(10, no_upper_shadow_count * 2)
    elif red_count >= lookback * 0.75:
        trend = "down"
        strength = 50 + int((red_count / lookback) * 30)
    else:
        trend = "ranging"
        strength = max(green_count, red_count) * 10
    
    return {
        "trend": trend,
        "strength": strength,
        "green_count": green_count,
        "red_count": red_count,
        "ha_candles": ha,
    }
