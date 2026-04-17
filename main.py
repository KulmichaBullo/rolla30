"""Rolla30 — FastAPI server for the trading dashboard."""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
import json

from data.mt5_feed import get_candles, get_current_price, get_account_info
from engine.fib_engine import analyze_timeframe
from engine.setup_scorer import score_setup
import httpx

TIMESFM_ENDPOINT = "https://kulmichabullo--rolla30-timesfm-forecast-endpoint.modal.run"
from engine.ha_trend import detect_ha_trend

app = FastAPI(title="Rolla30")

# Serve static files
app.mount("/static", StaticFiles(directory="dashboard/static"), name="static")


@app.get("/")
async def dashboard():
    """Serve the main dashboard."""
    return FileResponse("dashboard/index.html")


@app.get("/api/chart/{pair}/{timeframe}")
async def get_chart_data(pair: str, timeframe: str, count: int = 200):
    """Get candle data with fib analysis for a pair/timeframe."""
    candles = get_candles(pair, timeframe, count)
    
    if "error" in candles:
        return candles
    
    # Run fib analysis
    lookback = 10 if timeframe in ("H4", "D1") else 5
    analysis = analyze_timeframe(candles["candles"], lookback=lookback)
    
    # Heikin Ashi trend for M3 and M30
    ha_trend = None
    if timeframe in ("M3", "M30"):
        ha_trend = detect_ha_trend(candles["candles"], lookback=6)
    
    result = {
        "candles": candles["candles"],
        "analysis": {
            "trend": analysis.get("trend", ""),
            "current_price": analysis.get("current_price", 0),
            "fib_main": analysis.get("fib_main"),
            "fib_secondary": analysis.get("fib_secondary"),
            "confluences": analysis.get("confluences", []),
            "nearest_levels": analysis.get("nearest_levels", []),
            "swing_highs": analysis.get("swing_highs", []),
            "swing_lows": analysis.get("swing_lows", []),
        },
    }
    
    if ha_trend:
        result["analysis"]["ha_trend"] = ha_trend
    
    return result


@app.get("/api/setup/{pair}")
async def get_setup_score(pair: str):
    """Get setup score for a pair using multi-timeframe analysis."""
    # Fetch candles on multiple timeframes
    candles_4h = get_candles(pair, "H4", 200)
    candles_30m = get_candles(pair, "M30", 200)
    candles_3m = get_candles(pair, "M3", 200)
    
    if "error" in candles_4h or "error" in candles_30m:
        return {"error": "Failed to fetch candle data"}
    
    # Analyze each timeframe
    analysis_4h = analyze_timeframe(candles_4h["candles"], lookback=10)
    analysis_30m = analyze_timeframe(candles_30m["candles"], lookback=5)
    analysis_3m = None
    
    if "error" not in candles_3m:
        analysis_3m = analyze_timeframe(candles_3m["candles"], lookback=3)
    
    # Score the setup
    setup = score_setup(analysis_4h, analysis_30m, analysis_3m)
    
    # Add current price
    price = get_current_price(pair)
    setup["current_price"] = price
    
    return setup


@app.get("/api/account")
async def account():
    """Get account info."""
    return get_account_info()


@app.get("/api/price/{pair}")
async def price(pair: str):
    """Get current price."""
    return get_current_price(pair)


@app.get("/api/forecast/{pair}/{timeframe}")
async def forecast(pair: str, timeframe: str):
    """Get TimesFM price forecast."""
    candles = get_candles(pair, timeframe, 512)
    if "error" in candles:
        return {"error": candles["error"]}
    
    prices = [c["close"] for c in candles["candles"]]
    
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(TIMESFM_ENDPOINT, json={
                "prices": prices,
                "horizon": 24,
            })
            return resp.json()
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    import uvicorn
    print("Starting Rolla30 on http://localhost:8500")
    uvicorn.run(app, host="0.0.0.0", port=8500)
