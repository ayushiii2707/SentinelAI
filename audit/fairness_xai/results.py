"""Fairness & XAI runner: fairness audit + SHAP explanations -> persist."""
from core import result_store
from audit.fairness_xai.explainability import explain
from audit.fairness_xai.fairness import audit

EXP = "fairness_xai"


def run(system: dict) -> dict:
    preds = result_store.load_csv("pipeline", "test_predictions")
    fair = audit(system["test_df"], preds)
    xai = explain(system["model"], system["train_df"], system["test_df"])

    metrics = fair["metrics"]
    top = (xai["global_importance"].query("tier == 'ALL (mean over tiers)'")
           .sort_values("rank").head(5)["feature"].tolist())
    metrics["top_global_features"] = top
    metrics["explainability"] = xai["meta"]

    result_store.save_json(EXP, "fairness_metrics", metrics)
    result_store.save_csv(EXP, "group_metrics", fair["by_group"])
    result_store.save_csv(EXP, "per_tier_metrics", fair["per_tier"])
    result_store.save_csv(EXP, "confusion_matrices", fair["confusion"])
    result_store.save_csv(EXP, "shap_global_importance", xai["global_importance"])
    result_store.save_csv(EXP, "shap_incidents", xai["incidents"])
    result_store.save_csv(EXP, "shap_local_explanations", xai["local"])
    result_store.mark_complete(EXP, ["fairness_metrics.json", "group_metrics.csv", "per_tier_metrics.csv",
                                     "confusion_matrices.csv", "shap_global_importance.csv",
                                     "shap_incidents.csv", "shap_local_explanations.csv"])
    return metrics
