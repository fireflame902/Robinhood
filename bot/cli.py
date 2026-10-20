"""CLI entry points: backtest, paper trading, and signal-only checks.

Usage:
    python -m bot.cli backtest [SYMBOL ...]
    python -m bot.cli paper [SYMBOL ...]
    python -m bot.cli signal [SYMBOL ...]
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from . import config
from .backtest import run_backtest
from .broker import PaperBroker
from .data import fetch_history
from .strategy import add_signals, latest_signal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler(config.LOG_FILE), logging.StreamHandler()],
)
log = logging.getLogger("bot")


def cmd_backtest(symbols: list[str]) -> None:
    for symbol in symbols:
        df = fetch_history(symbol)
        result = run_backtest(df, symbol, config.SMA_SHORT, config.SMA_LONG, config.STARTING_CASH)
        print(f"\n=== {symbol} ===")
        print(f"Total return:   {result.total_return_pct:+.2f}%")
        print(f"Max drawdown:   {result.max_drawdown_pct:.2f}%")
        print(f"Trades:         {result.num_trades}")
        print(f"Win rate:       {result.win_rate_pct:.1f}%")


def cmd_signal(symbols: list[str]) -> None:
    """Compute today's signal per symbol without placing any order."""
    for symbol in symbols:
        df = fetch_history(symbol, period="6mo")
        sig = add_signals(df, config.SMA_SHORT, config.SMA_LONG)
        decision = latest_signal(sig)
        price = sig["close"].iloc[-1]
        print(f"{symbol}: {decision} (close={price:.2f}, "
              f"sma{config.SMA_SHORT}={sig['sma_short'].iloc[-1]:.2f}, "
              f"sma{config.SMA_LONG}={sig['sma_long'].iloc[-1]:.2f})")


def cmd_paper(symbols: list[str]) -> None:
    """Run one step of paper trading: compute signals, simulate fills, persist state."""
    broker = PaperBroker(state_path=Path(config.STATE_FILE), starting_cash=config.STARTING_CASH)
    equity = broker.get_cash()
    for symbol in symbols:
        equity += broker.get_position(symbol)  # placeholder, replaced below with market value

    for symbol in symbols:
        df = fetch_history(symbol, period="6mo")
        sig = add_signals(df, config.SMA_SHORT, config.SMA_LONG)
        decision = latest_signal(sig)
        price = float(sig["close"].iloc[-1])

        if decision == "BUY":
            total_equity = broker.get_cash() + sum(
                broker.get_position(s) * price for s in symbols
            )
            notional = min(total_equity * config.MAX_POSITION_PCT, broker.get_cash())
            if notional > 0:
                broker.buy(symbol, notional, price)
                log.info("PAPER BUY %s notional=%.2f price=%.2f", symbol, notional, price)
        elif decision == "SELL":
            if broker.get_position(symbol) > 0:
                broker.sell(symbol, price)
                log.info("PAPER SELL %s price=%.2f", symbol, price)
        else:
            log.info("HOLD %s price=%.2f", symbol, price)

    print(f"Cash: {broker.get_cash():.2f}")
    print(f"Positions: {broker.positions}")


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)

    command, rest = args[0], args[1:]
    symbols = rest or config.SYMBOLS

    if command == "backtest":
        cmd_backtest(symbols)
    elif command == "signal":
        cmd_signal(symbols)
    elif command == "paper":
        cmd_paper(symbols)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
