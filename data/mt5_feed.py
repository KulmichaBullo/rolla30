"""MT5 data feed for Rolla30."""
import subprocess
import json
import os

MT5_LOGIN = int(os.getenv("MT5_LOGIN", "0"))
MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
MT5_SERVER = os.getenv("MT5_SERVER", "")

SYMBOL_MAP = {
    "XAUUSD": "XAUUSDm",
    "GBPJPY": "GBPJPYm",
}


def _run_mt5_script(action_code: str) -> dict:
    """Run an MT5 Python script via Windows Python and return parsed JSON."""
    script = f'''import MetaTrader5 as mt5
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

login = {MT5_LOGIN}
password = "{MT5_PASSWORD}"
server = "{MT5_SERVER}"

mt5.initialize()
authorized = mt5.login(login, password=password, server=server)

if not authorized:
    print(json.dumps({{"error": "Login failed: " + str(mt5.last_error())}}))
    mt5.shutdown()
    exit()

result = {action_code}
print(json.dumps(result, default=str))
mt5.shutdown()
'''
    script_path = "/tmp/rolla30_mt5.py"
    with open(script_path, "w") as f:
        f.write(script)

    result = subprocess.run(
        ["/mnt/c/Windows/py.exe", script_path],
        capture_output=True, text=True, timeout=30,
    )
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        return {"error": f"JSON parse failed", "raw": result.stdout[:500], "stderr": result.stderr[:500]}


def get_candles(pair: str, timeframe: str, count: int = 200) -> dict:
    """Fetch OHLCV candles from MT5."""
    symbol = SYMBOL_MAP.get(pair, pair)
    tf_map = {
        "M3": "mt5.TIMEFRAME_M3",
        "M5": "mt5.TIMEFRAME_M5",
        "M15": "mt5.TIMEFRAME_M15",
        "M30": "mt5.TIMEFRAME_M30",
        "H1": "mt5.TIMEFRAME_H1",
        "H4": "mt5.TIMEFRAME_H4",
        "D1": "mt5.TIMEFRAME_D1",
        "W1": "mt5.TIMEFRAME_W1",
        "MN1": "mt5.TIMEFRAME_MN1",
    }
    tf_val = tf_map.get(timeframe, "mt5.TIMEFRAME_M30")

    action = f'''(
    mt5.symbol_select("{symbol}", True),
    rates := mt5.copy_rates_from_pos("{symbol}", {tf_val}, 0, {count}),
    {{"error": "No data: " + str(mt5.last_error())}} if rates is None else
    {{"symbol": "{symbol}", "timeframe": "{timeframe}", "candles": [
        {{"time": int(r["time"]), "open": float(r["open"]), "high": float(r["high"]),
          "low": float(r["low"]), "close": float(r["close"]), "volume": int(r["tick_volume"])}}
        for r in rates
    ]}}
)[-1]'''
    
    # Simpler approach
    action = f'''{{"test": "ok"}}'''
    
    # Actually let's use a proper script
    return _get_candles_impl(symbol, tf_val, timeframe, count)


def _get_candles_impl(symbol: str, tf_val: str, timeframe: str, count: int) -> dict:
    """Internal implementation."""
    script = f'''import MetaTrader5 as mt5
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

login = {MT5_LOGIN}
password = "{MT5_PASSWORD}"
server = "{MT5_SERVER}"

mt5.initialize()
authorized = mt5.login(login, password=password, server=server)

if not authorized:
    print(json.dumps({{"error": "Login failed"}}))
    mt5.shutdown()
    exit()

mt5.symbol_select("{symbol}", True)
rates = mt5.copy_rates_from_pos("{symbol}", {tf_val}, 0, {count})

if rates is None:
    print(json.dumps({{"error": "No data"}}))
else:
    candles = []
    for r in rates:
        candles.append({{
            "time": int(r["time"]),
            "open": float(r["open"]),
            "high": float(r["high"]),
            "low": float(r["low"]),
            "close": float(r["close"]),
            "volume": int(r["tick_volume"]),
        }})
    result = {{"symbol": "{symbol}", "timeframe": "{timeframe}", "candles": candles}}
    print(json.dumps(result))

mt5.shutdown()
'''
    script_path = "/tmp/rolla30_mt5.py"
    with open(script_path, "w") as f:
        f.write(script)

    result = subprocess.run(
        ["/mnt/c/Windows/py.exe", script_path],
        capture_output=True, text=True, timeout=30,
    )
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        return {"error": f"Parse failed", "raw": result.stdout[:200], "stderr": result.stderr[:200]}


def get_current_price(pair: str) -> dict:
    """Get current bid/ask for a pair."""
    symbol = SYMBOL_MAP.get(pair, pair)
    script = f'''import MetaTrader5 as mt5
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

mt5.initialize()
mt5.login({MT5_LOGIN}, password="{MT5_PASSWORD}", server="{MT5_SERVER}")
mt5.symbol_select("{symbol}", True)
tick = mt5.symbol_info_tick("{symbol}")
if tick:
    print(json.dumps({{"symbol": "{symbol}", "bid": float(tick.bid), "ask": float(tick.ask), "time": int(tick.time)}}))
else:
    print(json.dumps({{"error": "No tick"}}))
mt5.shutdown()
'''
    script_path = "/tmp/rolla30_mt5.py"
    with open(script_path, "w") as f:
        f.write(script)

    result = subprocess.run(
        ["/mnt/c/Windows/py.exe", script_path],
        capture_output=True, text=True, timeout=15,
    )
    try:
        return json.loads(result.stdout.strip())
    except:
        return {"error": "parse failed"}


def get_account_info() -> dict:
    """Get account balance/equity info."""
    script = f'''import MetaTrader5 as mt5
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

mt5.initialize()
mt5.login({MT5_LOGIN}, password="{MT5_PASSWORD}", server="{MT5_SERVER}")
account = mt5.account_info()
if account:
    print(json.dumps({{"balance": float(account.balance), "equity": float(account.equity),
        "currency": account.currency, "leverage": account.leverage,
        "margin": float(account.margin), "free_margin": float(account.margin_free)}}))
else:
    print(json.dumps({{"error": "No account"}}))
mt5.shutdown()
'''
    script_path = "/tmp/rolla30_mt5.py"
    with open(script_path, "w") as f:
        f.write(script)

    result = subprocess.run(
        ["/mnt/c/Windows/py.exe", script_path],
        capture_output=True, text=True, timeout=15,
    )
    try:
        return json.loads(result.stdout.strip())
    except:
        return {"error": "parse failed"}


if __name__ == "__main__":
    print("Testing MT5 feed...")
    print("Account:", get_account_info())
    print("XAUUSD price:", get_current_price("XAUUSD"))
    candles = get_candles("XAUUSD", "M30", 5)
    print(f"XAUUSD M30: {len(candles.get('candles', []))} candles")
