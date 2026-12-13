"""Historical and recent OHLCV data access via yfinance."""
from __future__ import annotations

import pandas as pd
import yfinance as yf


def fetch_history(symbol: str, period: str = "2y", interval: str = "1d") -> pd.DataFrame:
    """Fetch OHLCV history for a symbol. Raises if no data is returned."""
    df = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=True)
    if df.empty:
        raise ValueError(f"no data returned for {symbol!r}")
    df = df.rename(columns=str.lower)
    df.index.name = "date"
    return df[["open", "high", "low", "close", "volume"]]


def fetch_closes(symbols: list[str], period: str = "2y") -> pd.DataFrame:
    """Aligned daily close prices for multiple symbols (inner-joined dates)."""
    closes = {s: fetch_history(s, period=period)["close"] for s in symbols}
    return pd.DataFrame(closes).dropna()
