import pandas as pd

from bot.structure import analyze_structure


def _frame(highs, lows, closes):
    n = len(closes)
    return pd.DataFrame({
        "time": pd.date_range("2025-01-01", periods=n, freq="h"),
        "open": closes,
        "high": highs,
        "low": lows,
        "close": closes,
    })


def test_insufficient_history_returns_range():
    df = _frame([1, 2, 1], [0, 1, 0], [1, 1, 1])
    state = analyze_structure(df, lookback=1)
    assert state.trend == "RANGE"
    assert state.event == "NONE"


def test_state_has_event_fields():
    highs = [1,2,1,3,1,4,1,5,1,6,1,7,1,8,1,9,1,10,1,11,12]
    lows  = [0,1,0.5,1,0.8,2,1.2,3,1.5,4,2,5,2.5,6,3,7,3.5,8,4,9,10]
    closes = [(h+l)/2 for h,l in zip(highs,lows)]
    df = _frame(highs, lows, closes)
    state = analyze_structure(df, lookback=1)
    assert state.event in {"NONE", "BOS_UP", "BOS_DOWN", "CHOCH_UP", "CHOCH_DOWN"}
