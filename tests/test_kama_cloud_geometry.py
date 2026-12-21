import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "screen_kama_cloud_geometry.py"
SPEC = importlib.util.spec_from_file_location("screen_kama_cloud_geometry", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_geometry_is_causal_and_has_slope_acceleration_and_width():
    dates = pd.bdate_range("2022-01-03", periods=500)
    t = np.arange(len(dates), dtype=float)
    close = 100 * np.exp(0.0003 * t + 0.025 * np.sin(t / 19))
    frame = pd.DataFrame({
        "Open": close * 0.999, "High": close * 1.01,
        "Low": close * 0.99, "Close": close,
    }, index=dates)
    base = MODULE.cloud_geometry(frame)
    assert "slope_center_5" in base
    assert "accel_center_5" in base
    assert "width_change_5" in base
    assert "width_accel_5" in base
    assert "sessions_since_width_peak" in base
    changed = frame.copy()
    changed.iloc[-1, changed.columns.get_loc("Close")] *= 1.25
    changed.iloc[-1, changed.columns.get_loc("Open")] *= 1.25
    altered = MODULE.cloud_geometry(changed)
    # Signal geometry at t must not depend on prices after t. Forward labels are intentionally allowed to change when the final close changes.
    causal_cols = [c for c in base.columns if not c.startswith("forward_return_")]
    pd.testing.assert_frame_equal(base[causal_cols].iloc[:-1], altered[causal_cols].iloc[:-1])
    assert base["forward_return_5"].iloc[-6] != altered["forward_return_5"].iloc[-6]


def test_metrics_compare_feature_with_forward_return():
    frame = pd.DataFrame({
        "feature": np.arange(100, dtype=float),
        "target": np.arange(100, dtype=float) / 1000,
    })
    result = MODULE._metrics(frame, "feature", "target")
    assert result["n"] == 100
    assert result["spearman"] > 0.99
    assert result["top_minus_bottom_quintile"] > 0
