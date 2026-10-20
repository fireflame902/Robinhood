"""SMA crossover strategy: long when the short SMA is above the long SMA."""
from __future__ import annotations

import pandas as pd


def add_signals(df: pd.DataFrame, short: int, long: int) -> pd.DataFrame:
    """Return a copy of df with sma_short, sma_long, and position columns.

    position is 1 (long) when sma_short > sma_long, else 0 (flat).
    A trade happens on the bar where position changes from the prior bar.
    """
    out = df.copy()
    out["sma_short"] = out["close"].rolling(short).mean()
    out["sma_long"] = out["close"].rolling(long).mean()
    out["position"] = (out["sma_short"] > out["sma_long"]).astype(int)
    out.loc[out["sma_long"].isna(), "position"] = 0
    return out


def latest_signal(df_with_signals: pd.DataFrame) -> str:
    """BUY/SELL/HOLD for the most recent bar vs. the one before it."""
    if len(df_with_signals) < 2:
        return "HOLD"
    prev_pos = df_with_signals["position"].iloc[-2]
    cur_pos = df_with_signals["position"].iloc[-1]
    if prev_pos == 0 and cur_pos == 1:
        return "BUY"
    if prev_pos == 1 and cur_pos == 0:
        return "SELL"
    return "HOLD"
