import pandas as pd
from .models import Signal
from .indicators import ema, atr, detect_pattern
from .structure import analyze_structure
from .fibonacci import latest_impulse, fib_zone

def evaluate(symbol: str, h4: pd.DataFrame, h1: pd.DataFrame, m15: pd.DataFrame, cfg: dict) -> Signal:
    s = cfg["strategy"]

    h4 = h4.copy()
    h1 = h1.copy()
    m15 = m15.copy()

    for df in (h4, h1, m15):
        df["ema_fast"] = ema(df["close"], s["ema_fast"])
        df["ema_slow"] = ema(df["close"], s["ema_slow"])
    h1["atr"] = atr(h1, s["atr_period"])

    # Solo candele chiuse
    h4c = h4.iloc[:-1]
    h1c = h1.iloc[:-1]
    m15c = m15.iloc[:-1]

    if len(h4c) < 100 or len(h1c) < 100 or len(m15c) < 50:
        return Signal(symbol, "NO TRADE", 0, reason="storico insufficiente")

    st_h4 = analyze_structure(h4c.tail(400).reset_index(drop=True), s["swing_lookback"], s["structure_swings"])
    st_h1 = analyze_structure(h1c.tail(400).reset_index(drop=True), s["swing_lookback"], s["structure_swings"])

    if st_h4.trend == "RANGE":
        return Signal(symbol, "NO TRADE", 0, reason="H4 in range", trend="RANGE")

    if s["require_structure_alignment"] and st_h1.trend != st_h4.trend:
        return Signal(symbol, "NO TRADE", 25, reason=f"H4 {st_h4.trend}, H1 {st_h1.trend}", trend=st_h4.trend)

    trend = st_h4.trend
    side = "LONG" if trend == "BULLISH" else "SHORT"
    score = 35
    reasons = [f"struttura H4 {st_h4.reason}", f"struttura H1 {st_h1.reason}"]

    if st_h1.trend == trend:
        score += 20

    if s["require_bos"] and not st_h1.bos:
        return Signal(symbol, "NO TRADE", score, reason="BOS richiesto ma assente", trend=trend, bos=False)
    if st_h1.bos:
        score += 10
        reasons.append("BOS presente")

    last = h1c.iloc[-1]
    atr_value = float(last["atr"])
    if pd.isna(atr_value) or atr_value <= 0:
        return Signal(symbol, "NO TRADE", score, reason="ATR non disponibile", trend=trend)

    impulse = latest_impulse(h1c.tail(400).reset_index(drop=True), s["swing_lookback"], trend)
    if impulse is None:
        return Signal(symbol, "NO TRADE", score, reason="impulso non trovato", trend=trend)

    zlow, zhigh = fib_zone(impulse, trend, s["fib_zone_min"], s["fib_zone_max"])
    entry = float(last["close"])
    in_fib = zlow <= entry <= zhigh
    if in_fib:
        score += 20
        reasons.append("Fib 50-61,8")
    else:
        reasons.append("fuori zona Fib")

    pattern = detect_pattern(h1c)
    valid_pattern = (
        side == "LONG" and pattern in {"BULLISH_ENGULFING", "BULLISH_PINBAR", "INSIDE_BAR"}
    ) or (
        side == "SHORT" and pattern in {"BEARISH_ENGULFING", "BEARISH_PINBAR", "INSIDE_BAR"}
    )
    if valid_pattern:
        score += 15
        reasons.append(pattern)
    else:
        reasons.append(f"pattern non valido: {pattern}")

    m15_last = m15c.iloc[-1]
    m15_ok = (
        m15_last["close"] > m15_last["ema_fast"] if side == "LONG"
        else m15_last["close"] < m15_last["ema_fast"]
    )
    if m15_ok:
        score += 10
        reasons.append("M15 conferma")

    ema_filter = (
        last["ema_fast"] > last["ema_slow"] if side == "LONG"
        else last["ema_fast"] < last["ema_slow"]
    )
    if ema_filter:
        score += 5
        reasons.append("EMA allineate")

    if side == "LONG":
        stop = min(float(last["low"]) - 0.25 * atr_value, zlow - 0.15 * atr_value)
        risk = entry - stop
        target = entry + risk * s["minimum_rr"]
    else:
        stop = max(float(last["high"]) + 0.25 * atr_value, zhigh + 0.15 * atr_value)
        risk = stop - entry
        target = entry - risk * s["minimum_rr"]

    valid = (
        score >= s["minimum_score"]
        and in_fib
        and valid_pattern
        and (m15_ok or not s["require_m15_confirmation"])
        and risk > 0
    )

    if not valid:
        return Signal(symbol, "NO TRADE", score, reason="; ".join(reasons), trend=trend, pattern=pattern, bos=st_h1.bos, fib_in_zone=in_fib)

    return Signal(
        symbol=symbol,
        side=side,
        score=score,
        entry=entry,
        stop=float(stop),
        target=float(target),
        rr=float(s["minimum_rr"]),
        reason="; ".join(reasons),
        trend=trend,
        pattern=pattern,
        bos=st_h1.bos,
        fib_in_zone=in_fib,
    )
