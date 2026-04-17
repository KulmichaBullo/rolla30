# Rolla30 — Trading Dashboard

Multi-timeframe trading dashboard with Fibonacci analysis, swing detection, and AI-powered price forecasting using TimesFM 2.0.

## Features

- **4 Timeframes:** M3 | M30 | H4 | D1 — single horizontal row layout
- **Fibonacci Levels:** Auto-drawn from swing highs/lows with color-coded levels (0.382, 0.5, 0.618, 0.786, 0.886, 1.0)
- **Swing Detection:** Dynamic swing markers — broken swings auto-removed
- **Confluence Scoring:** A+/A/B/C setup grades based on multi-TF alignment
- **Golden Zone Boxes:** Highlighted 0.618–0.786 retracement zones
- **Heikin Ashi:** Toggle HA candles for trend smoothing
- **TimesFM Forecast:** Ghost candles showing predicted price range (q10–q90) via cloud GPU
- **Trendlines:** Diagonal support/resistance from swing points

## Architecture

```
main.py              FastAPI backend (port 8500)
engine.py            Swing detection, Fibonacci calculation, confluence scoring
data/mt5_feed.py     MT5 data feed (Exness-compatible symbols)
timesfm_modal.py     Modal.com cloud GPU service for TimesFM 2.0
dashboard/
  index.html         Dark theme UI
  script.js          TradingView Lightweight Charts integration
  style.css          Styling
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set MT5 credentials
export MT5_LOGIN=your_login
export MT5_PASSWORD=your_password
export MT5_SERVER=your_server

# Run
python main.py
```

Dashboard opens at http://localhost:8500

## AI Forecasting

Forecasts use Google TimesFM 2.0 (500M params) running on Modal.com T4 GPUs. The forecast endpoint is called when clicking the "FC" button on M30/H4/D1 timeframes.

Cold start: ~40s | Warm start: ~5s

## Fib Colors

| Level | Color |
|-------|-------|
| 0 / 1 | Gray |
| 0.236 / -0.27 | Red |
| 0.382 | Orange |
| 0.5 | Green |
| 0.618 | Teal |
| 0.786 | Cyan |
| -0.618 | Blue |

## License

MIT
