import numpy as np
import pandas as pd

def ema(s: pd.Series, period: int) -> pd.Series:
    return s.ewm(span=period, adjust=False).mean()

def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    prev_close = df["close"].shift(1)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev_close).abs(),
        (df["low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()

def confirmed_swing_lows(series: pd.Series, lookback: int):
    vals = series.to_numpy()
    out = []
    for i in range(lookback, len(vals) - lookback):
        w = vals[i-lookback:i+lookback+1]
        if vals[i] == np.min(w):
            out.append(i)
    return out

def confirmed_swing_highs(series: pd.Series, lookback: int):
    vals = series.to_numpy()
    out = []
    for i in range(lookback, len(vals) - lookback):
        w = vals[i-lookback:i+lookback+1]
        if vals[i] == np.max(w):
            out.append(i)
    return out

def detect_pattern(df: pd.DataFrame) -> str:
    if len(df) < 3:
        return "NONE"

    a, b, c = df.iloc[-3], df.iloc[-2], df.iloc[-1]

    if b["close"] < b["open"] and c["close"] > c["open"] and c["open"] <= b["close"] and c["close"] >= b["open"]:
        return "BULLISH_ENGULFING"

    if b["close"] > b["open"] and c["close"] < c["open"] and c["open"] >= b["close"] and c["close"] <= b["open"]:
        return "BEARISH_ENGULFING"

    body = abs(c["close"] - c["open"])
    rng = c["high"] - c["low"]
    lower = min(c["open"], c["close"]) - c["low"]
    upper = c["high"] - max(c["open"], c["close"])

    if rng > 0 and lower >= max(body * 2, rng * 0.5) and upper <= rng * 0.25:
        return "BULLISH_PINBAR"

    if rng > 0 and upper >= max(body * 2, rng * 0.5) and lower <= rng * 0.25:
        return "BEARISH_PINBAR"

    if c["high"] < b["high"] and c["low"] > b["low"]:
        return "INSIDE_BAR"

    return "NONE"
