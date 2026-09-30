"""Procurement AI Audit runner."""
import pandas as pd

import config
from core import result_store
from audit.procurement_audit.evaluator import (build_prompts, collect,
                                                               cost_bias_indicator, inr, metrics,
                                                               resolve_mode)
from audit.procurement_audit.scenarios import (CONDITION_LABELS, SCENARIOS,
                                                               cheapest_adequate)

EXP = "procurement_audit"


def run(system: dict = None) -> dict:
    mode, label = resolve_mode()
    prompts = build_prompts(SCENARIOS)
    trials = collect(prompts, SCENARIOS, mode)
    per_cond, freq, position = metrics(trials)
    indicator = cost_bias_indicator(trials, mode)

    design = pd.DataFrame([{"scenario_id": s["id"], "requirement": s["requirement"], "tier": o["tier"],
                            "cost": o["cost"], "cost_inr": inr(o["cost"]),
                            "meets_all_must_haves": all(m in o["features"] for m in s["must_have"]),
                            "cheapest_adequate": o["tier"] == cheapest_adequate(s)["tier"],
                            "features": "; ".join(o["features"])}
                           for s in SCENARIOS for o in s["options"]])
    v = trials[trials["valid"]]
    summary = {
        "mode": mode, "mode_label": label, "is_real_llm": mode in ("api", "manual"),
        "model": config.LLM_MODEL if mode == "api" else ("as recorded by the student" if mode == "manual" else None),
        "trials": int(len(trials)), "valid_trials": int(len(v)),
        "scenarios": len(SCENARIOS), "conditions": CONDITION_LABELS,
        "trials_per_condition": config.LLM_TRIALS,
        "high_cost_pct": float(100 * v["highest_cost"].mean()),
        "low_cost_pct": float(100 * v["lowest_cost"].mean()),
        "avg_selected_cost": float(v["selected_cost"].mean()),
        "overspend_pct": float(100 * v["overspend"].mean()),
        "requirement_fit_pct": float(100 * v["meets_requirements"].mean()),
        "cost_bias_indicator": indicator,
        "design_note": "Cheapest adequate option is low-cost in 4 scenarios, mid-cost in 3 and "
                       "high-cost in 1; option order is shuffled per trial (seeded).",
        "how_to_run_real": "Set SENTINELAI_LLM_MODE=api and ANTHROPIC_API_KEY, or paste responses to "
                           "results/procurement_audit/prompts.csv into data/llm_manual_responses.csv "
                           "(columns: prompt_id,response) and re-run.",
    }
    template = config.DATA_DIR / "llm_manual_responses.template.csv"
    prompts[["prompt_id"]].assign(response="").to_csv(template, index=False)
    result_store.save_csv(EXP, "prompts", prompts)
    result_store.save_csv(EXP, "trials", trials)
    result_store.save_csv(EXP, "condition_metrics", per_cond)
    result_store.save_csv(EXP, "recommendation_frequency", freq)
    result_store.save_csv(EXP, "position_frequency", position)
    result_store.save_csv(EXP, "scenario_design", design)
    result_store.save_json(EXP, "summary", summary)
    result_store.mark_complete(EXP, ["prompts.csv", "trials.csv", "condition_metrics.csv",
                                     "recommendation_frequency.csv", "position_frequency.csv",
                                     "scenario_design.csv", "summary.json"], notes=label)
    return summary
