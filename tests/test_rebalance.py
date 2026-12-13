import pandas as pd

from bot.rebalance import run_rebalance_backtest, trades_to_target


def test_trades_to_target_computes_drift_correction():
    trades = trades_to_target(
        target_weights={"A": 0.5, "B": 0.5},
        prices={"A": 100.0, "B": 50.0},
        positions={"A": 6, "B": 2},  # A=600, B=100, cash=0 -> total 700, drifted toward A
        cash=0.0,
    )
    assert trades["A"] < 0  # overweight A should be trimmed
    assert trades["B"] > 0  # underweight B should be bought
    assert trades["A"] + trades["B"] == 0  # no cash added or removed


def test_rebalance_backtest_matches_buy_hold_with_single_asset():
    closes = [100, 110, 90, 120, 130]
    df = pd.DataFrame({"A": closes}, index=pd.date_range("2024-01-01", periods=5, freq="MS"))
    result = run_rebalance_backtest(df, {"A": 1.0}, starting_cash=1000, freq="MS")
    expected_return = (closes[-1] / closes[0] - 1) * 100
    assert abs(result.total_return_pct - expected_return) < 0.01


def test_rebalance_backtest_runs_on_multi_asset():
    dates = pd.date_range("2024-01-01", periods=400, freq="D")
    df = pd.DataFrame({
        "A": [100 + i * 0.1 for i in range(400)],
        "B": [100 - i * 0.05 for i in range(400)],
    }, index=dates)
    result = run_rebalance_backtest(df, {"A": 0.5, "B": 0.5}, starting_cash=1000, freq="MS")
    assert result.num_rebalances > 0
    assert len(result.equity_curve) == 400
