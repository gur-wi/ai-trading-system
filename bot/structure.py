from dataclasses import dataclass
import pandas as pd
from .indicators import confirmed_swing_highs, confirmed_swing_lows

@dataclass
class StructureState:
    trend: str
    bos: bool
    last_high: float | None
    prev_high: float | None
    last_low: float | None
    prev_low: float | None
    reason: str

def analyze_structure(df: pd.DataFrame, lookback: int = 3, swings_needed: int = 4) -> StructureState:
    highs_idx = confirmed_swing_highs(df["high"], lookback)
    lows_idx = confirmed_swing_lows(df["low"], lookback)

    if len(highs_idx) < 2 or len(lows_idx) < 2:
        return StructureState("RANGE", False, None, None, None, None, "swing insufficienti")

    hi1, hi2 = highs_idx[-2], highs_idx[-1]
    lo1, lo2 = lows_idx[-2], lows_idx[-1]

    prev_high = float(df.iloc[hi1]["high"])
    last_high = float(df.iloc[hi2]["high"])
    prev_low = float(df.iloc[lo1]["low"])
    last_low = float(df.iloc[lo2]["low"])
    close = float(df.iloc[-1]["close"])

    hh = last_high > prev_high
    hl = last_low > prev_low
    lh = last_high < prev_high
    ll = last_low < prev_low

    if hh and hl:
        trend = "BULLISH"
        bos = close > prev_high
        reason = "HH + HL"
    elif lh and ll:
        trend = "BEARISH"
        bos = close < prev_low
        reason = "LH + LL"
    else:
        trend = "RANGE"
        bos = False
        reason = "struttura mista"

    return StructureState(trend, bos, last_high, prev_high, last_low, prev_low, reason)
