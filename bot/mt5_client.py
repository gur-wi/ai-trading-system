import MetaTrader5 as mt5
import pandas as pd

TF_MAP = {
    "M15": mt5.TIMEFRAME_M15,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
}

class MT5Client:
    def connect(self):
        if not mt5.initialize():
            raise RuntimeError(f"MT5 initialize fallito: {mt5.last_error()}")

    def shutdown(self):
        mt5.shutdown()

    def ensure_symbol(self, symbol: str):
        info = mt5.symbol_info(symbol)
        if info is None:
            raise RuntimeError(f"Simbolo non trovato: {symbol}")
        if not info.visible and not mt5.symbol_select(symbol, True):
            raise RuntimeError(f"Impossibile selezionare: {symbol}")

    def bars(self, symbol: str, timeframe: str, count: int) -> pd.DataFrame:
        self.ensure_symbol(symbol)
        rates = mt5.copy_rates_from_pos(symbol, TF_MAP[timeframe], 0, count)
        if rates is None or len(rates) == 0:
            raise RuntimeError(f"Nessun dato {symbol} {timeframe}: {mt5.last_error()}")
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        return df
