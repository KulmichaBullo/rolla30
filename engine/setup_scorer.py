"""Setup scorer for Rolla30 — grades trade setups A+/A/B/C/None."""
from typing import Dict, List, Optional


def score_setup(analysis_4h: Dict, analysis_30m: Dict, analysis_3m: Optional[Dict] = None) -> Dict:
    """Score a trading setup based on RollaExtra Hot strategy rules.
    
    Scoring criteria:
    - Fib confluence between timeframes (main factor)
    - Trend alignment across timeframes
    - Price near a key fib level (0.786, 0.618)
    - Confluence zones present
    
    Grades:
    - A+: Full confluence, trend aligned, price at key level
    - A: Strong setup, minor missing factor
    - B: Partial setup, forming
    - C: Weak, watch list only
    - None: No setup
    """
    score = 0
    reasons = []
    warnings = []
    
    # 1. Trend alignment (0-20 points)
    trend_4h = analysis_4h.get("trend", "")
    trend_30m = analysis_30m.get("trend", "")
    
    if trend_4h == trend_30m:
        score += 20
        reasons.append(f"Trend aligned ({trend_4h}) on 4H and 30min")
    elif trend_4h and trend_30m:
        score += 5
        warnings.append(f"Trend mismatch: 4H={trend_4h}, 30min={trend_30m}")
    
    # 2. Fib confluence (0-25 points)
    confluences_4h = analysis_4h.get("confluences", [])
    confluences_30m = analysis_30m.get("confluences", [])
    
    total_confluences = len(confluences_4h) + len(confluences_30m)
    if total_confluences >= 3:
        score += 25
        reasons.append(f"Strong fib confluence ({total_confluences} zones)")
    elif total_confluences >= 1:
        score += 15
        reasons.append(f"Fib confluence present ({total_confluences} zones)")
    
    # Cross-timeframe confluence: check if 4H and 30min fib levels overlap
    cross_confluence = _check_cross_tf_confluence(analysis_4h, analysis_30m)
    if cross_confluence:
        score += 15
        reasons.append(f"4H-30min fib confluence at {cross_confluence['price']}")
    
    # 3. Price proximity to key levels (0-20 points)
    nearest_30m = analysis_30m.get("nearest_levels", [])
    if nearest_30m:
        closest = nearest_30m[0]
        if closest["distance_pct"] < 0.1:
            score += 20
            reasons.append(f"Price at {closest['label']} level ({closest['price']})")
        elif closest["distance_pct"] < 0.3:
            score += 15
            reasons.append(f"Price near {closest['label']} level ({closest['distance_pct']}% away)")
        elif closest["distance_pct"] < 0.5:
            score += 10
            reasons.append(f"Price approaching {closest['label']} level")
    
    # 4. Key level bonus (0-10 points)
    key_levels = {"0.786", "0.618"}
    for level in nearest_30m:
        if any(k in level["label"] for k in key_levels):
            if level["distance_pct"] < 0.2:
                score += 10
                reasons.append(f"Price at KEY level {level['label']}")
                break
    
    # 5. Determine direction
    direction = _determine_direction(analysis_4h, analysis_30m)
    
    # 6. Assign grade
    if score >= 70:
        grade = "A+"
    elif score >= 55:
        grade = "A"
    elif score >= 35:
        grade = "B"
    elif score >= 20:
        grade = "C"
    else:
        grade = "NONE"
    
    # 7. Calculate R:R based on nearest fib targets
    rr = _calculate_rr(analysis_30m, direction)
    
    return {
        "grade": grade,
        "score": score,
        "direction": direction,
        "rr": rr,
        "reasons": reasons,
        "warnings": warnings,
        "confluences_4h": len(confluences_4h),
        "confluences_30m": len(confluences_30m),
        "cross_confluence": cross_confluence,
        "nearest_levels_30m": nearest_30m[:3],
    }


def _check_cross_tf_confluence(analysis_4h: Dict, analysis_30m: Dict, tolerance_pct: float = 0.15) -> Optional[Dict]:
    """Check if 4H and 30min fib levels overlap."""
    fib_4h = analysis_4h.get("fib_main", {}).get("levels", {})
    fib_30m = analysis_30m.get("fib_main", {}).get("levels", {})
    
    for label_4h, price_4h in fib_4h.items():
        for label_30m, price_30m in fib_30m.items():
            diff_pct = abs(price_4h - price_30m) / price_4h * 100
            if diff_pct <= tolerance_pct:
                return {
                    "price": round((price_4h + price_30m) / 2, 2),
                    "level_4h": label_4h,
                    "level_30m": label_30m,
                    "diff_pct": round(diff_pct, 4),
                }
    return None


def _determine_direction(analysis_4h: Dict, analysis_30m: Dict) -> str:
    """Determine trade direction based on analysis."""
    trend_4h = analysis_4h.get("trend", "")
    trend_30m = analysis_30m.get("trend", "")
    
    if trend_4h == "up" and trend_30m == "up":
        return "BUY"
    elif trend_4h == "down" and trend_30m == "down":
        return "SELL"
    elif trend_4h == "up":
        return "BUY (4H only)"
    elif trend_4h == "down":
        return "SELL (4H only)"
    return "NEUTRAL"


def _calculate_rr(analysis_30m: Dict, direction: str) -> Optional[float]:
    """Calculate approximate R:R based on nearest fib targets."""
    current = analysis_30m.get("current_price", 0)
    levels = analysis_30m.get("fib_main", {}).get("levels", {})
    
    if not current or not levels:
        return None
    
    # Find risk (nearest level against direction) and reward (next level with direction)
    if "BUY" in direction:
        # Entry near current, SL below at 0.786 or 1.0, TP at -0.27 or -0.618
        entry = current
        sl_levels = [v for v in levels.values() if v < current]
        tp_levels = [v for v in levels.values() if v > current]
    else:
        entry = current
        sl_levels = [v for v in levels.values() if v > current]
        tp_levels = [v for v in levels.values() if v < current]
    
    if sl_levels and tp_levels:
        risk = abs(entry - (sl_levels[-1] if "BUY" in direction else sl_levels[0]))
        reward = abs(entry - (tp_levels[0] if "BUY" in direction else tp_levels[-1]))
        if risk > 0:
            return round(reward / risk, 1)
    
    return None
