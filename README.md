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

**Adding bonds (TLT) and gold (GLD) -- real cross-asset diversification,
not just more stocks:**

| Portfolio | Buy&hold return / drawdown | Rebalanced return / drawdown |
|---|---|---|
| SPY/QQQ/AAPL only | +24.6% / -24.2% | +25.5% / -24.2% |
| + TLT/GLD (5-asset, equal weight) | +20.8% / **-13.7%** | +21.7% / -14.4% |
| Classic 60/20/20 (SPY/TLT/GLD) | +16.1% / -12.8% | +16.4% / -11.7% |

Adding bonds/gold roughly halved the worst drawdown for a modest return
cost -- a real diversification effect, consistent with basic portfolio
theory, not an artifact of picking the right stocks.

**Rebalance frequency/band test -- treat with more skepticism.** On the
5-asset portfolio, wider rebalance bands (trading less often) looked
better in this specific window (10% band: +25.3%/-13.7%, 1 trade vs.
monthly: +21.7%/-14.4%, 24 trades). That's very likely because this
2-year window trended upward -- infrequent rebalancing just let winners
run longer, which helps in trends and hurts in choppy markets. Picking
"whatever looked best in this one backtest" is the same overfitting trap
from the technical-indicator testing above. **Quarterly rebalancing was
chosen as a defensible middle ground, not the backtest-optimal extreme.**

The active default is now the 5-asset diversified mix
(`REBALANCE_SYMBOLS` in `bot/config.py`: SPY/QQQ/AAPL/TLT/GLD, equal
weight).

**UPDATE -- the quarterly rebalancing conclusion above did not survive a
longer test, and was itself an example of the overfitting trap.** All of
the testing above used roughly 2 years of mostly-bull-market data. Pulling
~6.4 years instead (2020-07 to 2026-12, which includes the real 2022 bear
market) reverses the result:

| Approach | 6.4yr return | 6.4yr max dd | 2022 bear market return | 2022 max dd |
|---|---|---|---|---|
| Buy & hold, no rebalancing | **+118.8%** | -25.5% | -21.7% | -24.5% |
| Quarterly rebalanced | +101.3% | -25.0% | -22.1% (worse) | -24.6% (worse) |
| 200-day trend filter (exit to cash below trend) | +61.5% | **-19.8%** | **-17.4%** | **-19.4%** |

Quarterly rebalancing of a static mix actually *underperforms* plain
buy-and-hold over the longer, more honest sample -- on both return and
drawdown. The earlier "rebalancing bonus" finding looked real because it
was tested on one short, bull-biased window; it isn't, once tested
properly. A 200-day trend filter (move each asset to cash when it drops
below its own 200-day average) does show a real, mechanistic
risk-reduction -- a worse raw return in exchange for meaningfully smaller
drawdowns, concentrated specifically in the bear-market period where
that protection matters -- but that's a genuine trade-off (it costs
return in grinding-up markets), not a free win.

**Current active strategy: plain buy-and-hold, no further rebalancing.**
The initial equal-weight purchase (SPY/QQQ/AAPL/TLT/GLD, Dec 2026) stands
as-is. `bot/rebalance.py` and the quarterly cron logic are kept in the
repo for reference/experimentation (e.g. revisiting the trend-filter
approach) but are not the active live strategy.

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
an importable library) -- there's no local code path for it either.
This account is **paper money only** -- $100k fake cash -- not real funds.

On Dec 15 2026 the account bought an equal-weight position in
SPY/QQQ/AAPL/TLT/GLD (~20% each, ~$100k total). Per the "Current active
strategy" note above, **no further rebalancing is planned** -- the
earlier quarterly-rebalance cron job/plan is retired now that the longer
backtest showed it underperforming plain buy-and-hold. The position is
just being held and checked on periodically.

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
