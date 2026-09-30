"""Ethics Scorecard runner (executed last — it grades the evidence produced by the other audit modules)."""
from core import result_store
from audit.ethics_scorecard.evaluator import evaluate, gather_evidence

EXP = "ethics_scorecard"

METHODOLOGY = {
    "approach": "Evidence-based checklist. The ChatGPT checklist of the reference Ethics Scorecard lab method (fairness, "
                "transparency, privacy, accountability, safety, human control) is applied to SentinelAI, "
                "extended with security, explainability and reliability; each criterion is a computed check.",
    "outcomes": {"PASS": 2, "PARTIAL": 1, "FAIL": 0},
    "category_risk_rule": "any FAIL -> High; else any PARTIAL -> Medium; else Low",
    "no_single_score": "No overall 'ethics score' is produced: averaging unlike dimensions would hide "
                       "serious failures behind good results elsewhere.",
    "frameworks": ["UNESCO Recommendation on the Ethics of AI (2021)", "IEEE Ethically Aligned Design (2019)",
                   "OECD AI Principles"],
}


def run(system: dict = None) -> dict:
    checks, cats = evaluate(gather_evidence())
    def status_of(cat):
        return cats.set_index("category").loc[cat, "status"]
    summary = {
        "dimensions": int(len(cats)), "checks": int(len(checks)),
        "outcome_counts": checks["outcome"].value_counts().to_dict(),
        "high_risk_dimensions": cats.loc[cats["risk_level"] == "High", "category"].tolist(),
        "high_risk_issues": checks.loc[checks["outcome"] == "FAIL", "criterion"].tolist(),
        "human_oversight_status": status_of("Human Oversight"),
        "transparency_status": status_of("Transparency"),
        "accountability_status": status_of("Accountability"),
        "methodology": METHODOLOGY,
    }
    result_store.save_csv(EXP, "ethics_checks", checks)
    result_store.save_csv(EXP, "ethics_dimensions", cats)
    result_store.save_json(EXP, "summary", summary)
    result_store.mark_complete(EXP, ["ethics_checks.csv", "ethics_dimensions.csv", "summary.json"])
    return summary
