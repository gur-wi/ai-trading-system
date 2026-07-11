import argparse
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

from bot.config import load_config
from bot.mt5_client import MT5Client
from bot.strategy import evaluate

def max_drawdown(series):
    peak = float("-inf")
    worst = 0.0
    for x in series:
        peak = max(peak, x)
        worst = min(worst, x - peak)
    return abs(worst)

def stats(df):
    if df.empty:
        return {
            "trades": 0, "win_rate": 0.0, "profit_factor": 0.0,
            "result_r": 0.0, "max_drawdown_r": 0.0
        }
    wins = df[df.result_r > 0]
    losses = df[df.result_r < 0]
    gross_win = wins.result_r.sum()
    gross_loss = abs(losses.result_r.sum())
    equity = df.result_r.cumsum()
    return {
        "trades": len(df),
        "win_rate": len(wins) / len(df) * 100,
        "profit_factor": gross_win / gross_loss if gross_loss else float("inf"),
        "result_r": df.result_r.sum(),
        "max_drawdown_r": max_drawdown(equity.tolist()),
    }

def grouped_report(df, col):
    rows = []
    for key, g in df.groupby(col):
        s = stats(g)
        rows.append({col: key, **s})
    return pd.DataFrame(rows)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", required=True)
    p.add_argument("--bars", type=int, default=20000)
    args = p.parse_args()

    cfg = load_config()
    bt = cfg["backtest"]

    mt = MT5Client()
    mt.connect()
    try:
        h1_all = mt.bars(args.symbol, "H1", args.bars).reset_index(drop=True)
        h4_all = mt.bars(args.symbol, "H4", max(3000, args.bars // 4)).reset_index(drop=True)
        m15_all = mt.bars(args.symbol, "M15", min(args.bars * 4, 60000)).reset_index(drop=True)
    finally:
        mt.shutdown()

    trades = []

    for i in range(bt["warmup_bars"], len(h1_all) - 2):
        t = h1_all.iloc[i]["time"]
        h1 = h1_all.iloc[:i+1]
        h4 = h4_all[h4_all.time <= t]
        m15 = m15_all[m15_all.time <= t]

        if len(h4) < 200 or len(m15) < 200:
            continue

        sig = evaluate(args.symbol, h4, h1, m15, cfg)
        if sig.side == "NO TRADE":
            continue

        result_r = None
        exit_time = None

        for j in range(i + 1, min(i + 1 + bt["max_holding_bars"], len(h1_all))):
            bar = h1_all.iloc[j]
            if sig.side == "LONG":
                stop_hit = bar.low <= sig.stop
                target_hit = bar.high >= sig.target
            else:
                stop_hit = bar.high >= sig.stop
                target_hit = bar.low <= sig.target

            if stop_hit and target_hit:
                result_r = -1.0 if bt["same_bar_policy"] == "stop_first" else sig.rr
                exit_time = bar.time
                break
            if stop_hit:
                result_r, exit_time = -1.0, bar.time
                break
            if target_hit:
                result_r, exit_time = float(sig.rr), bar.time
                break

        if result_r is None:
            continue

        trades.append({
            "entry_time": t,
            "exit_time": exit_time,
            "symbol": args.symbol,
            "side": sig.side,
            "trend": sig.trend,
            "pattern": sig.pattern,
            "bos": sig.bos,
            "fib_in_zone": sig.fib_in_zone,
            "score": sig.score,
            "entry": sig.entry,
            "stop": sig.stop,
            "target": sig.target,
            "result_r": result_r,
            "reason": sig.reason,
        })

    out = Path("output")
    out.mkdir(exist_ok=True)
    df = pd.DataFrame(trades)
    trades_path = out / f"backtest_{args.symbol}_v2.csv"
    df.to_csv(trades_path, index=False)

    if df.empty:
        print("Nessun trade trovato.")
        print("File:", trades_path.resolve())
        return

    total = stats(df)
    by_side = grouped_report(df, "side")
    by_pattern = grouped_report(df, "pattern")
    by_trend = grouped_report(df, "trend")

    by_side.to_csv(out / f"report_side_{args.symbol}.csv", index=False)
    by_pattern.to_csv(out / f"report_pattern_{args.symbol}.csv", index=False)
    by_trend.to_csv(out / f"report_trend_{args.symbol}.csv", index=False)

    equity = df.result_r.cumsum()
    plt.figure(figsize=(10, 5))
    plt.plot(df.entry_time, equity)
    plt.title(f"Equity Curve {args.symbol} V2")
    plt.xlabel("Data")
    plt.ylabel("R cumulativi")
    plt.tight_layout()
    plt.savefig(out / f"equity_{args.symbol}.png", dpi=150)
    plt.close()

    report = []
    report.append(f"SIMBOLO: {args.symbol}")
    for k, v in total.items():
        report.append(f"{k}: {v:.2f}" if isinstance(v, float) else f"{k}: {v}")
    report.append("\nPER DIREZIONE")
    report.append(by_side.to_string(index=False))
    report.append("\nPER PATTERN")
    report.append(by_pattern.to_string(index=False))

    report_path = out / f"report_{args.symbol}.txt"
    report_path.write_text("\n".join(report), encoding="utf-8")

    print(f"Trade: {total['trades']}")
    print(f"Win rate: {total['win_rate']:.2f}%")
    print(f"Profit factor: {total['profit_factor']:.2f}")
    print(f"Risultato: {total['result_r']:.2f} R")
    print(f"Max drawdown: {total['max_drawdown_r']:.2f} R")
    print("\nPER DIREZIONE")
    print(by_side.to_string(index=False))
    print("\nPER PATTERN")
    print(by_pattern.to_string(index=False))
    print("\nFile:", trades_path.resolve())
    print("Report:", report_path.resolve())

if __name__ == "__main__":
    main()
