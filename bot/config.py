"""Bot configuration: symbols, strategy params, and risk limits."""

SYMBOLS = ["SPY", "QQQ", "AAPL"]

# SMA crossover strategy parameters (kept for reference/experimentation;
# backtesting on real 2024-2026 data showed this underperforms buy-and-hold
# in most cases -- see README).
SMA_SHORT = 20
SMA_LONG = 50

# Rebalancing strategy (the active default -- see README): hold a fixed
# target allocation and periodically restore it. Diversified across equities
# (SPY/QQQ/AAPL), bonds (TLT), and gold (GLD) -- real backtesting showed this
# roughly halves max drawdown vs. an equity-only mix, for a modest return
# cost. Equal-weight across all five.
REBALANCE_SYMBOLS = ["SPY", "QQQ", "AAPL", "TLT", "GLD"]
TARGET_WEIGHTS = {s: 1 / len(REBALANCE_SYMBOLS) for s in REBALANCE_SYMBOLS}
REBALANCE_FREQ = "Q"  # pandas period alias: "Q" = quarterly, "M" = monthly

# Risk controls
STARTING_CASH = 10_000.00
MAX_POSITION_PCT = 0.25   # max fraction of equity in any single symbol
MAX_DAILY_LOSS_PCT = 0.03  # halt new entries for the day past this drawdown

STATE_FILE = "paper_state.json"
LOG_FILE = "bot.log"
