import pandas as pd

from scripts.backtest_kama_cloud_red_contraction_tranches import simulate


def _signals(red_tranche=False):
    index = pd.date_range("2026-01-01", periods=6, freq="B")
    frame = pd.DataFrame({
        "open": [100.0, 100.0, 100.0, 101.0, 102.0, 103.0],
        "close": [100.0, 100.0, 100.0, 101.0, 102.0, 103.0],
        "width": [0.10] * 6,
        "colour": [-1, -1, -1, 1, 1, 1],
        "first_narrow": [False, False, red_tranche, False, False, False],
        "narrowing": [False, False, red_tranche, False, False, False],
        "green_transition": [False, False, not red_tranche, red_tranche, False, False],
        "red_transition": [False] * 6,
    }, index=index)
    return frame


def test_green_adds_only_second_half_when_no_red_tranche_filled():
    stats, events = simulate(_signals(False), "TEST", 2)
    green = events.loc[events["reason"] == "green_confirmation_add_50"]
    assert len(green) == 1
    assert green.iloc[0]["old_position"] == 0.0
    assert green.iloc[0]["new_position"] == 0.5


def test_green_adds_second_half_to_partial_red_position():
    stats, events = simulate(_signals(True), "TEST", 2)
    green = events.loc[events["reason"] == "green_confirmation_add_50"]
    assert len(green) == 1
    assert green.iloc[0]["old_position"] == 0.25
    assert green.iloc[0]["new_position"] == 0.75
