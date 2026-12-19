import numpy as np
import pandas as pd

from predictorchatgpt.kama_cloud_components import (
    CLOUD_PERIODS, REFERENCE_PERIOD, build_cloud_component_candidates,
)


def test_all_nineteen_cloud_kamas_are_screened_causally(tmp_path):
    n = 520
    dates = pd.bdate_range("2020-01-01", periods=n)
    prices = pd.DataFrame({
        "Date": dates,
        "Close": 100 * np.exp(np.arange(n) * 0.0002 + 0.02 * np.sin(np.arange(n) / 13)),
    })
    prices.to_csv(tmp_path / "TEST_MI.csv", index=False)
    origins = dates[350:-20]
    rows = [
        {"ticker": "TEST.MI", "date": date, "horizon": h, "actual": 0.002,
         "category": "TEST", "isin": "TEST"}
        for date in origins for h in (10, 20)
    ]
    wf = pd.DataFrame(rows)
    base = build_cloud_component_candidates(wf, tmp_path)
    names = set(base.model.unique())
    for period in CLOUD_PERIODS:
        assert f"kama_cloud_component_{period}" in names
        assert f"kama_cloud_component_{period}_shrink50" in names
    assert "kama_cloud_19_breadth_regime" in names
    assert len(CLOUD_PERIODS) == 19 and REFERENCE_PERIOD == 100
    assert base.prediction.notna().all()

    changed = prices.copy()
    changed.loc[changed.index[-1], "Close"] *= 1.5
    changed.to_csv(tmp_path / "TEST_MI.csv", index=False)
    altered = build_cloud_component_candidates(wf, tmp_path)
    cols = ["ticker", "date", "horizon", "model", "prediction"]
    cutoff = dates[-2]
    pd.testing.assert_frame_equal(
        base.loc[base.date < cutoff, cols].reset_index(drop=True),
        altered.loc[altered.date < cutoff, cols].reset_index(drop=True),
    )
