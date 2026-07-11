import pandas as pd
from .indicators import confirmed_swing_highs, confirmed_swing_lows

def latest_impulse(df: pd.DataFrame, lookback: int, trend: str):
    highs = confirmed_swing_highs(df["high"], lookback)
    lows = confirmed_swing_lows(df["low"], lookback)

    if trend == "BULLISH":
        candidates = [(lo, hi) for lo in lows for hi in highs if lo < hi]
        if not candidates:
            return None
        lo, hi = max(candidates, key=lambda x: x[1])
        return float(df.iloc[lo]["low"]), float(df.iloc[hi]["high"])

    if trend == "BEARISH":
        candidates = [(hi, lo) for hi in highs for lo in lows if hi < lo]
        if not candidates:
            return None
        hi, lo = max(candidates, key=lambda x: x[1])
        return float(df.iloc[hi]["high"]), float(df.iloc[lo]["low"])

    return None

def fib_zone(impulse, trend: str, a: float, b: float):
    if trend == "BULLISH":
        low, high = impulse
        rng = high - low
        z1 = high - rng * a
        z2 = high - rng * b
    else:
        high, low = impulse
        rng = high - low
        z1 = low + rng * a
        z2 = low + rng * b
    return min(z1, z2), max(z1, z2)
