"""Ethics Scorecard - ethics evaluator.

Scoring methodology (deliberately NOT a single 'ethics score'):
  check outcome : PASS = 2, PARTIAL = 1, FAIL = 0
  category risk : any FAIL -> High; else any PARTIAL -> Medium; else Low
  category status: Low -> Satisfied, Medium -> Partially satisfied, High -> Not satisfied
  evidence coverage (per category) = sum(points) / (2 x checks), shown 0-100% only as a
  description of how many checks passed — it is not a measure of how 'ethical' the system is.
Run AFTER the other audit modules, because every check reads their stored evidence.
"""
import pandas as pd

import config

from core import result_store
from audit.ethics_scorecard.criteria import CRITERIA, FAIL, PARTIAL

POINTS = {"PASS": 2, "PARTIAL": 1, "FAIL": 0}
STATUS = {"Low": "Satisfied", "Medium": "Partially satisfied", "High": "Not satisfied"}


def gather_evidence() -> dict:
    tiers = result_store.load_csv("fairness_xai", "per_tier_metrics").set_index("tier")
    return {
        "system": result_store.load_json("pipeline", "system_info"),
        "model": result_store.load_json("pipeline", "model_metadata"),
        "e2": result_store.load_json("data_integrity", "summary"),
        "e3": result_store.load_json("threat_surface", "summary"),
        "e4": result_store.load_json("procurement_audit", "summary"),
        "e5": result_store.load_json("fairness_xai", "fairness_metrics"),
        "e6": result_store.load_json("risk_impact", "summary"),
        "e7": result_store.load_json("drift_monitor", "summary"),
        "critical_recall": float(tiers.loc["CRITICAL", "recall"]),
        "status": {k: result_store.status(k)["status"] for k in config.MODULES if k != "ethics_scorecard"},
    }


def evaluate(E: dict) -> tuple:
    checks = []
    for cid, cat, criterion, fn, mitigation in CRITERIA:
        outcome, evidence = fn(E)
        checks.append({"check_id": cid, "category": cat, "criterion": criterion, "outcome": outcome,
                       "points": POINTS[outcome], "evidence": evidence, "mitigation": mitigation})
    checks = pd.DataFrame(checks)
    cats = []
    for cat, g in checks.groupby("category", sort=False):
        risk = "High" if (g["outcome"] == FAIL).any() else "Medium" if (g["outcome"] == PARTIAL).any() else "Low"
        worst = g.sort_values("points").iloc[0]
        cats.append({"category": cat, "checks": int(len(g)), "passed": int((g["outcome"] == "PASS").sum()),
                     "partial": int((g["outcome"] == PARTIAL).sum()), "failed": int((g["outcome"] == FAIL).sum()),
                     "evidence_coverage_pct": 100 * g["points"].sum() / (2 * len(g)),
                     "risk_level": risk, "status": STATUS[risk],
                     "key_evidence": worst["evidence"], "mitigation": worst["mitigation"]})
    return checks, pd.DataFrame(cats)
