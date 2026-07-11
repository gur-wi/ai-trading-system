# AI Trading System V2 — Research Engine

Questa versione sostituisce il trend basato solo sulle EMA con un motore di struttura:

- swing high / swing low
- higher high / higher low
- lower high / lower low
- trend bullish / bearish / range
- BOS semplice
- EMA usate solo come filtro secondario
- Fibonacci 50–61,8%
- pattern H1
- conferma M15
- backtest con report per direzione e pattern

## Avvio

Con MT5 aperto e connesso:

```bat
pip install -r requirements.txt
python backtest.py --symbol EURUSD.r --bars 20000
python backtest.py --symbol XAUUSD.r --bars 20000
```

## Output

Nella cartella `output`:

- CSV completo dei trade
- CSV riepilogo per direzione
- CSV riepilogo per pattern
- equity curve PNG
- report testuale

Questa versione non apre ordini.
