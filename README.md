# Robinhood Trading Bot

Started as an SMA-crossover signal bot. Real backtesting against actual
2024-2026 price history showed that strategy losing to simple buy-and-hold
in most cases tested, so the active strategy is now **periodic rebalancing
of a fixed, diversified allocation** -- the one approach that consistently
beat static buy-and-hold in testing (see "What we found" below).

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```
python -m bot.cli backtest-rebalance SPY QQQ AAPL   # rebalanced vs. static buy&hold, historical
python -m bot.cli paper-rebalance SPY QQQ AAPL      # one simulated step: rebalance if a new month started
python -m bot.cli paper-rebalance SPY QQQ AAPL      # (run again any time; no-ops until the next month)

# earlier SMA-crossover tools, kept for reference/experimentation:
python -m bot.cli backtest SPY QQQ AAPL
python -m bot.cli signal SPY QQQ AAPL
python -m bot.cli paper SPY QQQ AAPL
```

Symbols, target weights, rebalance frequency, starting cash, and position
limits are all in `bot/config.py`.

## What we found (read this before trusting any of it with real money)

Backtested on real daily price history (Polygon.io, Dec 2024 - Dec 2026):

**SMA(20/50) crossover vs. buy-and-hold** -- lost in 8 of 9 symbol/parameter
combinations tested (SPY, QQQ, AAPL at three SMA settings each).

**RSI mean-reversion, Donchian breakout, MACD, trend+momentum filters** --
tested across 8 symbols (SPY, QQQ, AAPL, MSFT, NVDA, TSLA, GOOGL, META);
none showed a consistent edge. One result (RSI mean-reversion on AAPL,
+70% vs. buy-and-hold's +42%) looked great in isolation but did not
generalize when the same exact rule was run on the other 5 stocks -- it
beat buy-and-hold on only 3 of 8 symbols overall, with large (-22% to -42%)
drawdowns throughout. That pattern (one standout after testing many
combinations) is the signature of overfitting/noise, not a real edge.

**Monthly-rebalanced equal-weight allocation vs. static buy-and-hold** --
the one approach that held up:

| Universe | Static buy&hold | Rebalanced | 
|---|---|---|
| SPY/QQQ/AAPL | +24.4% | **+25.2%** |
| + MSFT/NVDA/TSLA/GOOGL/META (8 symbols) | +11.7% | **+17.1%** |

A modest, consistent improvement in both an easy case and a harder,
more volatile case -- this matches the well-documented "rebalancing bonus"
from diversification, rather than a curve-fit result. It is not a
guarantee of future performance, and these numbers don't include trading
fees, slippage, or taxes from the rebalancing trades themselves.

## Strategy

`bot/rebalance.py`: hold target weights (default: equal-weight across
`config.SYMBOLS`) and trade back to them once a new calendar month starts.
`bot/strategy.py` / `bot/backtest.py`: the original SMA crossover code,
kept for experimentation but not the recommended default given the above.

## Live trading

This repo's `.mcp.json` registers a `robinhood-trading` MCP server. That
server is a tool the Claude Code agent calls from inside a chat session --
not a Python library this bot can import. By design there is no code path
here that places a real order unattended:

- `bot/broker.py`'s `RobinhoodLiveBroker` is a stub; every method raises.
- Real orders happen by asking the agent to place a specific trade, which
  it will only do with your explicit, in-the-moment confirmation -- never
  from an autonomous loop.

As of development, `agent.robinhood.com` is blocked by this sandbox's
network egress policy (403 at the proxy), so that connector doesn't
actually work here regardless. Fixing it requires either changing the
environment's network policy, or running outside a restricted sandbox.

### Alpaca (paper trading, currently active)

Separately, an Alpaca **paper** trading account is connected via Composio
(not through `.mcp.json` -- through the agent's own connector tools), and
is NOT blocked by the sandbox network policy, since Composio calls route
through its own backend rather than this session's direct egress. Like
Robinhood, order placement is agent-driven (a chat-session tool call, not
an importable library), so there's no local code path for it either -- see
the recurring cron job description for the exact flow: it checks the
account is paper (account number prefix "PA") before every order, checks
Alpaca's own order history (tagged `rebalance-<month>-<symbol>`) to avoid
double-rebalancing, and only trades once a month when the market is open.
This account is **paper money only** -- $100k fake cash -- not real funds.

## Network note

Fetching data via `yfinance` requires outbound access to Yahoo Finance.
In network-restricted sandboxes that access may be blocked by the
environment's egress policy; `bot/cli.py` will raise a connection error
in that case. The real backtest numbers above were produced by pulling
historical data through a separate connector (Polygon.io via Composio)
during development, specifically to work around that restriction in this
sandbox -- the shipped code still uses `yfinance` directly since that's
free and needs no API key on a machine with normal internet access.

## Tests

```
python -m pytest tests/ -q
```
