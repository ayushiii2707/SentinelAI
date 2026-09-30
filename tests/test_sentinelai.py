"""SentinelAI test suite.  Run:  python -m pytest -q

The runner test executes the full audit (~40 s) so every other test reads fresh results.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from core import evaluation, result_store  # noqa: E402
from core.preprocessing import FEATURE_COLUMNS, check_required_columns, load_raw  # noqa: E402
from audit.drift_monitor import triggers  # noqa: E402
from audit.drift_monitor.drift import compute_psi, ks_per_feature, make_drifted_window  # noqa: E402

MODULE_KEYS = list(config.MODULES)


@pytest.fixture(scope="session", autouse=True)
def run_pipeline():
    import run_all_experiments
    assert run_all_experiments.main() == 0, "experiment runner failed"


# ---- runner / results -----------------------------------------------------------------------------
def test_all_results_generated():
    for key in ["pipeline", "final_audit", *MODULE_KEYS]:
        assert result_store.status(key)["status"] == "COMPLETE", key


def test_result_files_listed_exist():
    for key in ["pipeline", *MODULE_KEYS]:
        for f in result_store.status(key)["files"]:
            assert (config.RESULTS_DIR / key / f).exists(), f"{key}/{f}"


def test_headline_metrics_finite():
    e5 = result_store.load_json("fairness_xai", "fairness_metrics")
    e7 = result_store.load_json("drift_monitor", "summary")
    values = [*e5["overall_selection"].values(), e5["fairness"]["demographic_parity_difference"],
              e5["fairness"]["equalized_odds_difference"], e7["current_accuracy"], e7["max_ks_observed"],
              e7["max_psi_observed"]]
    assert all(v is not None and math.isfinite(v) for v in values)
    windows = result_store.load_csv("drift_monitor", "window_results")
    assert len(windows) == config.N_DRIFT_WINDOWS + 1
    assert np.isfinite(windows[["accuracy", "max_ks", "psi", "dpd", "eod"]].to_numpy()).all()


def test_loading_missing_results_raises():
    with pytest.raises(result_store.ResultsNotFound):
        result_store.load_json("does_not_exist", "summary")


# ---- preprocessing / model ------------------------------------------------------------------------
def test_no_missing_required_columns():
    df = load_raw("train")
    assert check_required_columns(df) == []
    assert df["priority"].isin(config.PRIORITY_ORDER).all()
    assert len(df) == 125_973 and len(FEATURE_COLUMNS) == 41


def test_novel_attacks_are_mapped():
    assert load_raw("novel")["attack_category"].notna().all()


def test_model_loads_and_predicts():
    from core.model import IncidentPriorityModel
    m = IncidentPriorityModel.load()
    sample = pd.read_csv(config.SAMPLE_DIR / "sample_incidents.csv")
    proba = m.predict_proba(sample)
    assert list(proba.columns) == config.PRIORITY_ORDER
    assert np.allclose(proba.sum(axis=1), 1.0)
    assert set(m.predict(sample)) <= set(config.PRIORITY_ORDER)
    assert m.metadata["random_state"] == config.RANDOM_STATE


# ---- fairness metrics -----------------------------------------------------------------------------
def test_fairness_metrics_on_known_example():
    y_true = np.array([1, 0, 1, 0, 1, 0, 1, 0])
    y_pred = np.array([1, 0, 1, 0, 1, 1, 1, 1])
    group = np.array(["a"] * 4 + ["b"] * 4)
    gaps = evaluation.fairness_gaps(y_true, y_pred, group)
    assert gaps["demographic_parity_difference"] == pytest.approx(0.5)     # 0.5 vs 1.0
    assert gaps["equalized_odds_difference"] == pytest.approx(1.0)         # FPR 0 vs 1


# ---- drift: KS and PSI ------------------------------------------------------------------------------
def test_psi_identical_is_zero_and_shift_is_positive():
    rng = np.random.RandomState(0)
    a = rng.normal(size=5000)
    assert compute_psi(a, a) == pytest.approx(0.0, abs=1e-9)
    assert compute_psi(a, a + 1.0) > 0.25


def test_ks_detects_shift():
    rng = np.random.RandomState(0)
    ref = pd.DataFrame({"x": rng.normal(size=3000)})
    same = ks_per_feature(ref, pd.DataFrame({"x": rng.normal(size=3000)}), ["x"])["ks_stat"].iloc[0]
    moved = ks_per_feature(ref, pd.DataFrame({"x": rng.normal(1, 1, size=3000)}), ["x"])["ks_stat"].iloc[0]
    assert same < 0.05 < moved


def test_drift_windows_are_reproducible():
    from core.model import load_data
    _, test_df, novel_df = load_data()
    w1, _ = make_drifted_window(test_df, novel_df, 3)
    w2, _ = make_drifted_window(test_df, novel_df, 3)
    pd.testing.assert_frame_equal(w1, w2)


# ---- trigger logic ------------------------------------------------------------------------------
BASE = {"max_ks": 0.01, "psi": 0.0, "dpd": 0.30, "eod": 0.01, "accuracy": 0.99}


def _row(**kw):
    return {**BASE, **kw}


def test_trigger_normal_monitor_review():
    t = triggers.thresholds(BASE)
    assert triggers.evaluate_window(_row(), t)["status"] == triggers.NORMAL
    assert triggers.evaluate_window(_row(max_ks=0.01 + 0.6 * config.DRIFT_MARGIN), t)["status"] == triggers.MONITOR
    r = triggers.evaluate_window(_row(eod=0.01 + 2 * config.FAIRNESS_MARGIN), t)
    assert r["status"] == triggers.REVIEW and r["fairness_flag"] and not r["drift_flag"]
    r = triggers.evaluate_window(_row(accuracy=0.99 - 2 * config.PERFORMANCE_MARGIN), t)
    assert r["status"] == triggers.REVIEW and r["performance_flag"]


def test_control_window_does_not_trigger():
    e7 = result_store.load_json("drift_monitor", "summary")
    assert e7["control_window"]["status"] == "NORMAL"


# ---- dashboard ----------------------------------------------------------------------------------
@pytest.mark.parametrize("page", ["overview", "incident_queue", *MODULE_KEYS, "final_report"])
def test_dashboard_pages_render(page):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(f"from dashboard import components as ui, {page}\nui.inject_css()\n{page}.render()",
                             default_timeout=120)
    at.run()
    assert not at.exception, [e.value for e in at.exception]


def test_dashboard_app_shell_loads():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.run()
    assert not at.exception


def test_landing_page_uses_real_results():
    from dashboard.landing import TEMPLATE, landing_data
    d = landing_data()
    assert "/*__SENTINEL_DATA__*/{}" in TEMPLATE.read_text()
    assert d["stats"]["total"] == 125_973
    assert all(math.isfinite(v) for v in d["stats"].values() if isinstance(v, float))
    assert len(d["layers"]) == len(MODULE_KEYS) and len(d["alerts"]) > 0
