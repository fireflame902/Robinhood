"""Vectorized backtest of the SMA crossover strategy on historical data."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .strategy import add_signals


@dataclass
class BacktestResult:
    symbol: str
    equity_curve: pd.Series
    trades: pd.DataFrame
    total_return_pct: float
    max_drawdown_pct: float
    num_trades: int
    win_rate_pct: float


def run_backtest(df: pd.DataFrame, symbol: str, short: int, long: int,
                  starting_cash: float) -> BacktestResult:
    sig = add_signals(df, short, long)

    # Trade on the bar after a signal change (can't fill at the close that produced it).
    sig["trade_position"] = sig["position"].shift(1).fillna(0)
    sig["daily_return"] = sig["close"].pct_change().fillna(0)
    sig["strategy_return"] = sig["daily_return"] * sig["trade_position"]

    equity = starting_cash * (1 + sig["strategy_return"]).cumprod()
    equity.name = "equity"

    running_max = equity.cummax()
    drawdown = (equity - running_max) / running_max
    max_dd = drawdown.min() * 100

    changes = sig["trade_position"].diff().fillna(0)
    entries = sig.index[changes == 1]
    exits = sig.index[changes == -1]

    trades = []
    for entry in entries:
        later_exits = [e for e in exits if e > entry]
        exit_date = later_exits[0] if later_exits else sig.index[-1]
        entry_price = sig.loc[entry, "close"]
        exit_price = sig.loc[exit_date, "close"]
        trades.append({
            "entry_date": entry,
            "exit_date": exit_date,
            "entry_price": entry_price,
            "exit_price": exit_price,
            "return_pct": (exit_price / entry_price - 1) * 100,
        })
    trades_df = pd.DataFrame(trades)

    total_return = (equity.iloc[-1] / starting_cash - 1) * 100
    win_rate = (trades_df["return_pct"] > 0).mean() * 100 if not trades_df.empty else 0.0

    return BacktestResult(
        symbol=symbol,
        equity_curve=equity,
        trades=trades_df,
        total_return_pct=total_return,
        max_drawdown_pct=max_dd,
        num_trades=len(trades_df),
        win_rate_pct=win_rate,
    )
