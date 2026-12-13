"""Target-weight rebalancing: hold a fixed allocation, periodically restore it.

This is the "buy-and-hold-plus" approach: instead of trying to time entries
and exits (which backtesting showed doesn't reliably beat the market, see
README), hold a diversified set of symbols at fixed target weights and
periodically trade back to those weights. The rebalancing itself captures a
small, well-documented "rebalancing bonus" from selling relative winners and
buying relative losers across imperfectly-correlated assets.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


def trades_to_target(target_weights: dict[str, float], prices: dict[str, float],
                      positions: dict[str, float], cash: float) -> dict[str, float]:
    """Dollar amount to buy (+) or sell (-) per symbol to reach target weights.

    Uses only current cash + holdings value; never borrows.
    """
    total_value = cash + sum(positions.get(s, 0.0) * prices[s] for s in target_weights)
    trades = {}
    for symbol, weight in target_weights.items():
        target_value = total_value * weight
        current_value = positions.get(symbol, 0.0) * prices[symbol]
        trades[symbol] = target_value - current_value
    return trades


@dataclass
class RebalanceBacktestResult:
    equity_curve: pd.Series
    total_return_pct: float
    max_drawdown_pct: float
    num_rebalances: int


def run_rebalance_backtest(price_df: pd.DataFrame, target_weights: dict[str, float],
                            starting_cash: float, freq: str = "Q") -> RebalanceBacktestResult:
    """price_df: date-indexed DataFrame with one close-price column per symbol.

    freq: a pandas period alias -- "M" for monthly, "Q" for quarterly.
    """
    symbols = list(target_weights.keys())
    shares = {s: (starting_cash * target_weights[s]) / price_df[s].iloc[0] for s in symbols}
    equity_curve = []
    last_period = None
    num_rebalances = 0

    periods = price_df.index.to_period(freq)
    for date, period in zip(price_df.index, periods):
        row = price_df.loc[date]
        port_value = sum(shares[s] * row[s] for s in symbols)
        if last_period is not None and period != last_period:
            for s in symbols:
                shares[s] = (port_value * target_weights[s]) / row[s]
            num_rebalances += 1
        last_period = period
        equity_curve.append(port_value)

    equity = pd.Series(equity_curve, index=price_df.index, name="equity")
    total_return = (equity.iloc[-1] / starting_cash - 1) * 100
    running_max = equity.cummax()
    max_dd = ((equity - running_max) / running_max).min() * 100

    return RebalanceBacktestResult(
        equity_curve=equity,
        total_return_pct=round(float(total_return), 2),
        max_drawdown_pct=round(float(max_dd), 2),
        num_rebalances=num_rebalances,
    )
