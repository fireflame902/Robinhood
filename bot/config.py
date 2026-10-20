"""Bot configuration: symbols, strategy params, and risk limits."""

SYMBOLS = ["SPY", "QQQ", "AAPL"]

# SMA crossover strategy parameters
SMA_SHORT = 20
SMA_LONG = 50

# Risk controls
STARTING_CASH = 10_000.00
MAX_POSITION_PCT = 0.25   # max fraction of equity in any single symbol
MAX_DAILY_LOSS_PCT = 0.03  # halt new entries for the day past this drawdown

STATE_FILE = "paper_state.json"
LOG_FILE = "bot.log"
