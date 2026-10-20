# Robinhood SMA Crossover Bot

A simple starter trading bot: SMA(20/50) crossover signal, a vectorized
backtester, and a JSON-ledger paper broker. No real money moves on its own.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```
python -m bot.cli backtest SPY QQQ AAPL   # historical performance
python -m bot.cli signal SPY QQQ AAPL     # today's BUY/SELL/HOLD, no orders
python -m bot.cli paper SPY QQQ AAPL      # one simulated-fill step, persisted to paper_state.json
```

Symbols, SMA windows, starting cash, and position-size limits are in `bot/config.py`.

## Strategy

`bot/strategy.py`: long when the 20-day SMA is above the 50-day SMA, flat
otherwise (classic golden/death cross). `bot/backtest.py` replays this on
history and reports total return, max drawdown, trade count, and win rate.

## Live trading

This repo's `.mcp.json` registers a `robinhood-trading` MCP server. That
server is a tool the Claude Code agent calls from inside a chat session —
not a Python library this bot can import. By design there is no code path
here that places a real order unattended:

- `bot/broker.py`'s `RobinhoodLiveBroker` is a stub; every method raises.
- Real orders happen by asking the agent to place a specific trade, which
  it will only do with your explicit, in-the-moment confirmation — never
  from an autonomous loop.

To go live: run `python -m bot.cli signal ...` (or schedule it), and when it
prints `BUY`/`SELL`, tell the agent to execute that specific trade via the
`robinhood-trading` MCP server.

## Network note

Fetching historical/live data via `yfinance` requires outbound access to
Yahoo Finance hosts. In network-restricted sandboxes (including this one)
that access may be blocked by the environment's egress policy — `bot/cli.py`
will raise a connection error in that case. Run on a machine/environment
whose network policy allows it, or swap `bot/data.py` for an allowed data
provider.

## Tests

```
python -m pytest tests/ -q
```
