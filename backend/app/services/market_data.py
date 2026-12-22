from __future__ import annotations
from datetime import datetime, timedelta, timezone
import math
import hashlib

import numpy as np
import pandas as pd

# Small metadata set; app works for any symbol via synthetic fallback.
KNOWN_STOCKS = {
    "AAPL": {"name": "Apple Inc.", "exchange": "NASDAQ", "currency": "USD", "base": 189.0},
    "TSLA": {"name": "Tesla Inc.", "exchange": "NASDAQ", "currency": "USD", "base": 175.0},
    "MSFT": {"name": "Microsoft Corp.", "exchange": "NASDAQ", "currency": "USD", "base": 415.0},
    "GOOGL": {"name": "Alphabet Inc.", "exchange": "NASDAQ", "currency": "USD", "base": 168.0},
    "AMZN": {"name": "Amazon.com Inc.", "exchange": "NASDAQ", "currency": "USD", "base": 182.0},
    "NVDA": {"name": "NVIDIA Corp.", "exchange": "NASDAQ", "currency": "USD", "base": 120.0},
    "META": {"name": "Meta Platforms", "exchange": "NASDAQ", "currency": "USD", "base": 500.0},
    "INFY": {"name": "Infosys Ltd", "exchange": "NSE", "currency": "INR", "base": 1500.0},
    "TCS": {"name": "Tata Consultancy Services", "exchange": "NSE", "currency": "INR", "base": 3900.0},
    "RELIANCE": {"name": "Reliance Industries", "exchange": "NSE", "currency": "INR", "base": 2900.0},
}


def _seed_for(symbol: str) -> int:
    return int(hashlib.sha256(symbol.upper().encode()).hexdigest()[:8], 16)


def get_stock_meta(symbol: str) -> dict:
    s = symbol.upper().strip()
    if s in KNOWN_STOCKS:
        return {"symbol": s, **KNOWN_STOCKS[s]}
    base = 50 + (_seed_for(s) % 500)
    return {"symbol": s, "name": f"{s} Corp.", "exchange": "SIM", "currency": "USD", "base": float(base)}


def generate_history(symbol: str, periods: int = 240, interval_minutes: int = 5) -> pd.DataFrame:
    """Generate realistic-looking intraday OHLCV history. Uses yfinance if available; else synthetic."""
    meta = get_stock_meta(symbol)
    now = datetime.now(timezone.utc)
    try:
        import yfinance as yf  # type: ignore
        ticker = yf.Ticker(symbol)
        df = ticker.history(period="7d", interval="5m")
        if df is not None and not df.empty:
            df = df.tail(periods).reset_index()
            ts_col = "Datetime" if "Datetime" in df.columns else "Date"
            out = pd.DataFrame({
                "timestamp": pd.to_datetime(df[ts_col], utc=True),
                "open": df["Open"].astype(float),
                "high": df["High"].astype(float),
                "low": df["Low"].astype(float),
                "close": df["Close"].astype(float),
                "volume": df["Volume"].astype(float),
            })
            return out.dropna()
    except Exception:
        pass

    rng = np.random.default_rng(_seed_for(symbol))
    prices = [meta["base"]]
    drift = rng.normal(0, 0.0005)
    for _ in range(periods - 1):
        shock = rng.normal(0, 0.004)
        prices.append(max(1.0, prices[-1] * (1 + drift + shock)))
    prices = np.array(prices)
    rows = []
    for i, close in enumerate(prices):
        ts = now - timedelta(minutes=interval_minutes * (periods - i))
        open_p = close * (1 + rng.normal(0, 0.001))
        high = max(open_p, close) * (1 + abs(rng.normal(0, 0.002)))
        low = min(open_p, close) * (1 - abs(rng.normal(0, 0.002)))
        volume = float(abs(rng.normal(1_000_000, 200_000)) + 10000)
        rows.append({"timestamp": ts, "open": float(open_p), "high": float(high), "low": float(low), "close": float(close), "volume": volume})
    return pd.DataFrame(rows)


def compute_indicators(df: pd.DataFrame) -> dict:
    close = df["close"]
    returns = close.pct_change().fillna(0)
    sma_20 = close.rolling(20).mean().iloc[-1]
    sma_50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else close.mean()
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    macd = (ema_12 - ema_26).iloc[-1]
    signal_line = (ema_12 - ema_26).ewm(span=9, adjust=False).mean().iloc[-1]
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain.iloc[-1] / loss.iloc[-1] if loss.iloc[-1] and not math.isnan(float(loss.iloc[-1])) and float(loss.iloc[-1]) != 0 else 100.0
    rsi = 100 - (100 / (1 + rs)) if rs != float("inf") else 100.0
    mid = close.rolling(20).mean()
    std = close.rolling(20).std().fillna(0)
    upper = (mid + 2 * std).iloc[-1]
    lower = (mid - 2 * std).iloc[-1]
    volatility = float(returns.std() * math.sqrt(252))
    momentum = float((close.iloc[-1] / close.iloc[-10] - 1) * 100) if len(close) >= 10 else 0.0
    return {
        "sma_20": round(float(sma_20), 4),
        "sma_50": round(float(sma_50), 4),
        "ema_12": round(float(ema_12.iloc[-1]), 4),
        "ema_26": round(float(ema_26.iloc[-1]), 4),
        "macd": round(float(macd), 4),
        "macd_signal": round(float(signal_line), 4),
        "rsi_14": round(float(rsi), 4),
        "bb_upper": round(float(upper), 4),
        "bb_lower": round(float(lower), 4),
        "volatility": round(volatility, 6),
        "momentum_pct": round(momentum, 4),
        "latest_return_pct": round(float(returns.iloc[-1] * 100), 4),
    }


def get_quote(symbol: str) -> dict:
    meta = get_stock_meta(symbol)
    df = generate_history(symbol, periods=120)
    indicators = compute_indicators(df)
    last = df.iloc[-1]
    prev = df.iloc[-2]
    current = float(last["close"])
    previous_close = float(prev["close"])
    change = current - previous_close
    change_pct = (change / previous_close) * 100 if previous_close else 0.0
    history = df.tail(60).copy()
    history["timestamp"] = pd.to_datetime(history["timestamp"], utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "symbol": meta["symbol"],
        "name": meta["name"],
        "exchange": meta["exchange"],
        "currency": meta["currency"],
        "current_price": round(current, 4),
        "previous_close": round(previous_close, 4),
        "change": round(change, 4),
        "change_percent": round(change_pct, 4),
        "volume": round(float(last["volume"]), 2),
        "timestamp": pd.to_datetime(last["timestamp"], utc=True).to_pydatetime(),
        "indicators": indicators,
        "history": history.to_dict(orient="records"),
    }
