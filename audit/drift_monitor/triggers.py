"""Drift Monitor, step 7 - human-review trigger logic.

Thresholds are RELATIVE TO BASELINE (as in the reference drift-audit method):
    drift       : max KS  > baseline max KS + DRIFT_MARGIN        or
                  PSI(score) > baseline PSI + PSI_MARGIN
    fairness    : DPD > baseline DPD + FAIRNESS_MARGIN            or
                  EOD > baseline EOD + FAIRNESS_MARGIN
    performance : accuracy < baseline accuracy - PERFORMANCE_MARGIN   (added for SentinelAI)

Status per window:
    HUMAN REVIEW REQUIRED - any of the three flags (the supplied rule, extended with performance)
    MONITOR               - no flag, but some metric has used >= MONITOR_FRACTION of its margin
    NORMAL                - otherwise
This is a simulated governance mechanism: it routes decisions to people, it never shuts a
real system down by itself.
"""
import config

NORMAL, MONITOR, REVIEW = "NORMAL", "MONITOR", "HUMAN REVIEW REQUIRED"


def thresholds(baseline: dict) -> dict:
    m = config.MONITOR_FRACTION
    return {
        "ks": {"baseline": baseline["max_ks"], "margin": config.DRIFT_MARGIN,
               "review": baseline["max_ks"] + config.DRIFT_MARGIN,
               "monitor": baseline["max_ks"] + m * config.DRIFT_MARGIN},
        "psi": {"baseline": baseline["psi"], "margin": config.PSI_MARGIN,
                "review": baseline["psi"] + config.PSI_MARGIN,
                "monitor": baseline["psi"] + m * config.PSI_MARGIN},
        "dpd": {"baseline": baseline["dpd"], "margin": config.FAIRNESS_MARGIN,
                "review": baseline["dpd"] + config.FAIRNESS_MARGIN,
                "monitor": baseline["dpd"] + m * config.FAIRNESS_MARGIN},
        "eod": {"baseline": baseline["eod"], "margin": config.FAIRNESS_MARGIN,
                "review": baseline["eod"] + config.FAIRNESS_MARGIN,
                "monitor": baseline["eod"] + m * config.FAIRNESS_MARGIN},
        "accuracy": {"baseline": baseline["accuracy"], "margin": config.PERFORMANCE_MARGIN,
                     "review": baseline["accuracy"] - config.PERFORMANCE_MARGIN,
                     "monitor": baseline["accuracy"] - m * config.PERFORMANCE_MARGIN},
        "monitor_fraction": m,
    }


def evaluate_window(row: dict, t: dict) -> dict:
    drift_flag = row["max_ks"] > t["ks"]["review"] or row["psi"] > t["psi"]["review"]
    fairness_flag = row["dpd"] > t["dpd"]["review"] or row["eod"] > t["eod"]["review"]
    performance_flag = row["accuracy"] < t["accuracy"]["review"]
    reasons = []
    if row["max_ks"] > t["ks"]["review"]:
        reasons.append(f"Drift threshold exceeded (max KS {row['max_ks']:.3f} > {t['ks']['review']:.3f})")
    if row["psi"] > t["psi"]["review"]:
        reasons.append(f"Score drift threshold exceeded (PSI {row['psi']:.3f} > {t['psi']['review']:.3f})")
    if row["dpd"] > t["dpd"]["review"]:
        reasons.append(f"Fairness threshold exceeded (DPD {row['dpd']:.3f} > {t['dpd']['review']:.3f})")
    if row["eod"] > t["eod"]["review"]:
        reasons.append(f"Fairness threshold exceeded (EOD {row['eod']:.3f} > {t['eod']['review']:.3f})")
    if performance_flag:
        reasons.append(f"Performance degradation detected (accuracy {row['accuracy']:.3f} < "
                       f"{t['accuracy']['review']:.3f})")

    warnings = []
    if not reasons:
        for key in ["ks", "psi", "dpd", "eod"]:
            value = row["max_ks"] if key == "ks" else row[key]
            if value > t[key]["monitor"]:
                warnings.append(f"{key.upper()} above early-warning level ({value:.3f} > {t[key]['monitor']:.3f})")
        if row["accuracy"] < t["accuracy"]["monitor"]:
            warnings.append(f"Accuracy below early-warning level ({row['accuracy']:.3f})")

    status = REVIEW if reasons else (MONITOR if warnings else NORMAL)
    return {"drift_flag": drift_flag, "fairness_flag": fairness_flag,
            "performance_flag": performance_flag, "review_flag": bool(reasons),
            "status": status, "reasons": "; ".join(reasons or warnings)}


def governance_action(first_drift, first_fair, first_perf, most_affected_group) -> str:
    """Extends the decision logic of the reference drift-audit method with the performance trigger."""
    firsts = [w for w in (first_drift, first_fair, first_perf) if w is not None]
    if not firsts:
        return ("No thresholds breached across simulated windows relative to baseline; "
                "continue routine monitoring.")
    first = min(firsts)
    if first_fair is not None or first_perf is not None:
        parts = []
        if first_drift is not None:
            parts.append(f"distributional drift (first at window {first_drift})")
        if first_fair is not None:
            parts.append(f"fairness-gap breach (first at window {first_fair})")
        if first_perf is not None:
            parts.append(f"performance degradation (first at window {first_perf})")
        return (f"Thresholds breached relative to baseline: {', '.join(parts)}. Starting at window "
                f"{first}, route all automatically prioritised incidents to mandatory analyst review "
                f"(no auto-ranking is trusted without sign-off), with priority attention to the "
                f"'{most_affected_group}' segment, whose accuracy fell the most. Retrain on current "
                f"traffic (including the new attack types) and re-run this audit before resuming "
                f"normal human-in-the-loop operation.")
    return (f"Feature drift breached its baseline-relative threshold at window {first_drift} without a "
            f"fairness or performance violation (yet). Recommend closer monitoring and a retraining "
            f"evaluation; fairness and accuracy should be tracked closely as drift compounds.")
