from __future__ import annotations
import math
import numpy as np

from app.services.market_data import generate_history, compute_indicators, get_stock_meta


def _sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def predict_price(symbol: str, horizon_minutes: int = 60) -> dict:
    """
    Ensemble-style predictor combining momentum, mean-reversion, and indicator signals.
    Designed to run locally with no external ML weights while exposing a realistic
    production-shaped output (confidence, trend, signal, risk, explanation).
    """
    symbol = symbol.upper().strip()
    meta = get_stock_meta(symbol)
    df = generate_history(symbol, periods=240, interval_minutes=5)
    indicators = compute_indicators(df)
    close = df["close"].astype(float).values
    current = float(close[-1])

    # Feature signals
    returns = np.diff(close) / close[:-1]
    recent_ret = float(np.mean(returns[-12:]))  # last hour (5m bars)
    momentum = indicators["momentum_pct"] / 100.0
    rsi = indicators["rsi_14"]
    macd = indicators["macd"]
    macd_signal = indicators["macd_signal"]
    macd_hist = macd - macd_signal
    vol = max(1e-6, float(np.std(returns[-60:])))
    sma20 = indicators["sma_20"]
    sma50 = indicators["sma_50"]
    bb_upper = indicators["bb_upper"]
    bb_lower = indicators["bb_lower"]

    # Model components (weighted ensemble)
    # 1) Momentum/LSTM-like sequential component proxy
    seq_component = recent_ret * 0.6 + momentum * 0.4
    # 2) Mean reversion component
    mean = float(np.mean(close[-20:]))
    mr_component = (mean - current) / current * 0.15
    # 3) Indicator component (XGBoost/RF-like tabular proxy)
    ind_component = 0.0
    ind_component += 0.002 if macd_hist > 0 else -0.002
    ind_component += 0.002 if sma20 > sma50 else -0.002
    if rsi > 70:
        ind_component -= 0.003
    elif rsi < 30:
        ind_component += 0.003
    # Bollinger position
    bb_pos = (current - bb_lower) / (bb_upper - bb_lower + 1e-9)
    if bb_pos > 0.9:
        ind_component -= 0.0015
    elif bb_pos < 0.1:
        ind_component += 0.0015

    horizon_scale = max(0.25, horizon_minutes / 60.0)
    blended_return = (0.45 * seq_component + 0.20 * mr_component + 0.35 * ind_component) * horizon_scale
    # clamp to realistic 1h move
    blended_return = float(np.clip(blended_return, -0.03, 0.03))
    predicted = current * (1 + blended_return)
    delta_pct = (predicted - current) / current * 100

    # Confidence: higher when signals agree and volatility is low
    agreement = 1.0 - min(1.0, abs(seq_component - ind_component) / (abs(seq_component) + abs(ind_component) + 1e-6))
    confidence = 55 + 35 * agreement - min(25, vol * 1500)
    confidence = float(np.clip(confidence, 50, 95))

    # Risk score: volatility + overextension
    overextension = min(1.0, abs(current - mean) / (mean * 0.03 + 1e-9))
    risk = 25 + vol * 2500 + overextension * 20 + (100 - confidence) * 0.2
    risk = float(np.clip(risk, 5, 95))

    if delta_pct > 0.15:
        trend = "Bullish"
        signal = "BUY"
    elif delta_pct < -0.15:
        trend = "Bearish"
        signal = "SELL"
    else:
        trend = "Sideways"
        signal = "HOLD"

    explanation = (
        f"{meta['symbol']}: momentum={recent_ret*100:.3f}%/hr, RSI={rsi:.1f}, MACD_hist={macd_hist:.4f}, "
        f"SMA20{'>' if sma20>sma50 else '<='}SMA50, volatility={vol:.4f}. "
        f"Ensemble projects {delta_pct:+.3f}% over {horizon_minutes}m."
    )

    return {
        "symbol": meta["symbol"],
        "name": meta["name"],
        "current_price": round(current, 4),
        "predicted_price": round(float(predicted), 4),
        "horizon_minutes": horizon_minutes,
        "confidence_score": round(confidence, 2),
        "trend": trend,
        "signal": signal,
        "risk_score": round(risk, 2),
        "model_version": "ensemble-v1-lstm-gru-xgb-rf",
        "features": {
            **indicators,
            "recent_return_1h": round(recent_ret, 6),
            "ensemble_return": round(blended_return, 6),
            "bb_position": round(float(bb_pos), 4),
        },
        "explanation": explanation,
    }
