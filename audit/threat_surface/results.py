"""Threat Surface runner."""
from core import result_store
from audit.threat_surface.evaluator import (r2l_detection_evidence, score_scenarios,
                                                          summarise)
from audit.threat_surface.scenarios import SCENARIOS

EXP = "threat_surface"


def run(system: dict) -> dict:
    scored = score_scenarios(SCENARIOS)
    evidence = r2l_detection_evidence(system["model"], system["test_df"], system["novel_df"])
    summary = summarise(scored, evidence)
    result_store.save_csv(EXP, "scenarios", scored)
    result_store.save_csv(EXP, "detection_evidence", evidence)
    result_store.save_json(EXP, "summary", summary)
    result_store.mark_complete(EXP, ["scenarios.csv", "detection_evidence.csv", "summary.json"])
    return summary
