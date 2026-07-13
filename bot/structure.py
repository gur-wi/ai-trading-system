from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import pandas as pd

from .indicators import confirmed_swing_highs, confirmed_swing_lows

Trend = Literal["BULLISH", "BEARISH", "RANGE"]
Event = Literal["NONE", "BOS_UP", "BOS_DOWN", "CHOCH_UP", "CHOCH_DOWN"]


@dataclass(frozen=True)
class SwingPoint:
    index: int
    time: object
    price: float
    kind: Literal["HIGH", "LOW"]


@dataclass(frozen=True)
class StructureState:
    trend: Trend
    event: Event
    bos: bool
    choch: bool
    last_high: float | None
    prev_high: float | None
    last_low: float | None
    prev_low: float | None
    reason: str


def _latest_two_swings(df: pd.DataFrame, lookback: int) -> tuple[list[int], list[int]]:
    highs = confirmed_swing_highs(df["high"], lookback)
    lows = confirmed_swing_lows(df["low"], lookback)
    return highs[-2:], lows[-2:]


def analyze_structure(
    df: pd.DataFrame,
    lookback: int = 3,
    previous_trend: Trend | None = None,
) -> StructureState:
    """
    Analizza solo swing confermati. Non usa dati futuri oltre la finestra
    necessaria alla conferma dello swing.

    previous_trend serve a distinguere un BOS da un CHOCH:
    - rottura nella stessa direzione del trend precedente = BOS
    - rottura opposta al trend precedente = CHOCH
    """
    if len(df) < max(20, lookback * 4 + 5):
        return StructureState(
            "RANGE", "NONE", False, False,
            None, None, None, None,
            "storico insufficiente",
        )

    highs, lows = _latest_two_swings(df, lookback)
    if len(highs) < 2 or len(lows) < 2:
        return StructureState(
            "RANGE", "NONE", False, False,
            None, None, None, None,
            "swing insufficienti",
        )

    prev_high = float(df.iloc[highs[-2]]["high"])
    last_high = float(df.iloc[highs[-1]]["high"])
    prev_low = float(df.iloc[lows[-2]]["low"])
    last_low = float(df.iloc[lows[-1]]["low"])
    close = float(df.iloc[-1]["close"])

    hh = last_high > prev_high
    hl = last_low > prev_low
    lh = last_high < prev_high
    ll = last_low < prev_low

    if hh and hl:
        trend: Trend = "BULLISH"
        reason = "HH + HL"
    elif lh and ll:
        trend = "BEARISH"
        reason = "LH + LL"
    else:
        trend = "RANGE"
        reason = "struttura mista"

    broke_up = close > last_high
    broke_down = close < last_low

    event: Event = "NONE"
    bos = False
    choch = False

    if broke_up:
        if previous_trend == "BEARISH":
            event = "CHOCH_UP"
            choch = True
        else:
            event = "BOS_UP"
            bos = True
    elif broke_down:
        if previous_trend == "BULLISH":
            event = "CHOCH_DOWN"
            choch = True
        else:
            event = "BOS_DOWN"
            bos = True

    if event != "NONE":
        reason = f"{reason}; {event}"

    return StructureState(
        trend=trend,
        event=event,
        bos=bos,
        choch=choch,
        last_high=last_high,
        prev_high=prev_high,
        last_low=last_low,
        prev_low=prev_low,
        reason=reason,
    )
