import pandas as pd

from bot.strategy import add_signals, latest_signal


def _df(closes):
    return pd.DataFrame({
        "open": closes, "high": closes, "low": closes, "close": closes,
        "volume": [1] * len(closes),
    }, index=pd.date_range("2024-01-01", periods=len(closes)))


def test_buy_signal_on_crossover():
    # Flat then rising prices should push short SMA above long SMA.
    closes = [100] * 10 + [100 + i for i in range(1, 11)]
    df = _df(closes)
    sig = add_signals(df, short=3, long=5)
    assert latest_signal(sig) in {"BUY", "HOLD"}
    assert sig["position"].iloc[-1] == 1


def test_sell_signal_on_crossunder():
    closes = [100 + i for i in range(1, 11)] + [100] * 10
    df = _df(closes)
    sig = add_signals(df, short=3, long=5)
    assert sig["position"].iloc[-1] == 0


def test_hold_with_insufficient_history():
    df = _df([100, 101])
    sig = add_signals(df, short=3, long=5)
    assert latest_signal(sig) == "HOLD"
