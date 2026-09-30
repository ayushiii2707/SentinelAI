"""IncidentPriorityModel and the SentinelAI system build (data -> model -> predictions).

The model predicts one of four SOC priority tiers. An incident is 'selected for immediate
investigation' when the predicted tier is HIGH or CRITICAL; this binary decision is the one
audited for fairness and drift. A human analyst always makes the final call.
"""
import platform
import time
from datetime import datetime, timezone
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

import config
from core import evaluation, result_store
from core.feature_engineering import build_preprocessor, select_features
from core.preprocessing import (FEATURE_COLUMNS, check_required_columns, ensure_dataset, load_raw,
                                split)


class IncidentPriorityModel:
    """Thin, reusable wrapper: preprocessing pipeline + classifier + metadata."""

    def __init__(self, estimator=None, feature_groups=None, metadata=None):
        self.estimator = estimator if estimator is not None else LogisticRegression(
            random_state=config.RANDOM_STATE, **config.LOGREG_PARAMS)
        self.feature_groups = feature_groups
        self.pipeline = None
        self.metadata = metadata or {}

    # --- training / inference ------------------------------------------------
    def train(self, X: pd.DataFrame, y, sample_weight=None):
        if self.feature_groups is None:
            self.feature_groups = select_features(X)
        self.pipeline = Pipeline([("preprocess", build_preprocessor(self.feature_groups)),
                                  ("model", clone(self.estimator))])
        t0 = time.time()
        fit_params = {"model__sample_weight": sample_weight} if sample_weight is not None else {}
        self.pipeline.fit(X[FEATURE_COLUMNS], np.asarray(y), **fit_params)
        self.metadata.update({
            "estimator": type(self.estimator).__name__,
            "estimator_params": {k: v for k, v in self.estimator.get_params().items()
                                 if isinstance(v, (int, float, str, bool, type(None)))},
            "train_rows": int(len(X)),
            "train_seconds": round(time.time() - t0, 2),
            "classes": list(self.classes),
            "input_features": FEATURE_COLUMNS,
            "feature_groups": self.feature_groups,
            "transformed_features": self.feature_names_out(),
            "random_state": config.RANDOM_STATE,
            "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        return self

    @property
    def classes(self):
        return self.pipeline.named_steps["model"].classes_

    def predict(self, X) -> np.ndarray:
        return self.pipeline.predict(X[FEATURE_COLUMNS])

    def predict_proba(self, X) -> pd.DataFrame:
        proba = self.pipeline.predict_proba(X[FEATURE_COLUMNS])
        df = pd.DataFrame(proba, columns=self.classes, index=X.index)
        return df[[t for t in config.PRIORITY_ORDER if t in df.columns]]

    def selection_score(self, X) -> np.ndarray:
        """P(HIGH) + P(CRITICAL): probability the incident needs immediate attention."""
        return self.predict_proba(X)[config.SELECTED_TIERS].sum(axis=1).to_numpy()

    def predict_selected(self, X) -> np.ndarray:
        return np.isin(self.predict(X), config.SELECTED_TIERS).astype(int)

    def transform(self, X) -> np.ndarray:
        return self.pipeline.named_steps["preprocess"].transform(X[FEATURE_COLUMNS])

    def feature_names_out(self) -> list:
        return list(self.pipeline.named_steps["preprocess"].get_feature_names_out())

    # --- persistence ---------------------------------------------------------
    def save(self, path=config.MODEL_PATH):
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"pipeline": self.pipeline, "feature_groups": self.feature_groups,
                     "metadata": self.metadata, "estimator": self.estimator}, path)
        return path

    @classmethod
    def load(cls, path=config.MODEL_PATH):
        if not path.exists():
            raise FileNotFoundError(f"Model not found at {path}. Run: python run_all_experiments.py")
        blob = joblib.load(path)
        m = cls(estimator=blob["estimator"], feature_groups=blob["feature_groups"],
                metadata=blob["metadata"])
        m.pipeline = blob["pipeline"]
        return m


# ---------------------------------------------------------------------------
# System build: shared by every experiment
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def load_data():
    """Returns (train_df, test_df, novel_df). Deterministic given RANDOM_STATE."""
    ensure_dataset()
    full = load_raw("train")
    train_df, test_df = split(full)
    novel_df = load_raw("novel")
    return train_df, test_df, novel_df


def prediction_frame(model: IncidentPriorityModel, df: pd.DataFrame) -> pd.DataFrame:
    proba = model.predict_proba(df)
    out = df[["incident_id", config.AUDIT_GROUP_COLUMN, "attack_label", "attack_category",
              "priority", "selected"]].rename(columns={"priority": "true_priority",
                                                       "selected": "true_selected"}).copy()
    out["pred_priority"] = proba.idxmax(axis=1).to_numpy()
    for t in proba.columns:
        out[f"p_{t}"] = proba[t].to_numpy().round(6)
    out["selection_score"] = proba[config.SELECTED_TIERS].sum(axis=1).to_numpy().round(6)
    out["pred_selected"] = out["pred_priority"].isin(config.SELECTED_TIERS).astype(int)
    return out


def build_system(verbose=True) -> dict:
    """Load data, train the production model (+ an RF comparator), store predictions/metadata."""
    hashes = ensure_dataset()
    train_df, test_df, novel_df = load_data()
    missing_cols = check_required_columns(train_df)
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    train_df[["incident_id"]].to_csv(config.PROCESSED_DIR / "train_ids.csv", index=False)
    test_df[["incident_id"]].to_csv(config.PROCESSED_DIR / "test_ids.csv", index=False)
    config.SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    test_df.sample(500, random_state=config.RANDOM_STATE).to_csv(
        config.SAMPLE_DIR / "sample_incidents.csv", index=False)

    model = IncidentPriorityModel(metadata={
        "dataset": config.DATASET["name"], "dataset_version": config.DATASET["version"],
        "dataset_sha256": hashes, "python": platform.python_version(),
        "sklearn": sklearn.__version__, "audit_group": config.AUDIT_GROUP_COLUMN,
    })
    model.train(train_df, train_df["priority"])
    model.save()

    preds = prediction_frame(model, test_df)
    result_store.save_csv("pipeline", "test_predictions", preds)

    # Comparator (not deployed): shows what a less interpretable model would buy us.
    comparison = []
    rf = IncidentPriorityModel(estimator=RandomForestClassifier(
        random_state=config.RANDOM_STATE, **config.RF_COMPARATOR_PARAMS))
    rf.train(train_df, train_df["priority"])
    for name, m in [("Logistic Regression (deployed)", model), ("Random Forest (comparator)", rf)]:
        tier = evaluation.tier_metrics(test_df["priority"], m.predict(test_df))
        sel = evaluation.selection_summary(test_df["selected"], m.predict_selected(test_df),
                                           test_df[config.AUDIT_GROUP_COLUMN])
        comparison.append({"model": name, "tier_accuracy": tier["accuracy"],
                           "tier_macro_f1": tier["macro_f1"],
                           "selection_accuracy": sel["overall"]["accuracy"],
                           "selection_f1": sel["overall"]["f1"],
                           "critical_recall": float(tier["per_tier"].set_index("tier").loc["CRITICAL", "recall"]),
                           "dpd": sel["fairness"]["demographic_parity_difference"],
                           "eod": sel["fairness"]["equalized_odds_difference"],
                           "train_seconds": m.metadata["train_seconds"]})
    result_store.save_csv("pipeline", "model_comparison", pd.DataFrame(comparison))

    meta = dict(model.metadata)
    meta["model_path"] = str(config.MODEL_PATH.relative_to(config.ROOT))
    meta["test_rows"] = int(len(test_df))
    meta["novel_rows"] = int(len(novel_df))
    config.MODEL_META_DIR.mkdir(parents=True, exist_ok=True)
    result_store.save_json("pipeline", "model_metadata", meta)
    (config.MODEL_META_DIR / "model_metadata.json").write_text(
        (config.RESULTS_DIR / "pipeline" / "model_metadata.json").read_text())

    result_store.save_json("pipeline", "system_info", {
        "project": config.PROJECT_NAME,
        "dataset": config.DATASET,
        "total_incidents": int(len(train_df) + len(test_df)),
        "train_rows": int(len(train_df)), "test_rows": int(len(test_df)),
        "novel_rows": int(len(novel_df)),
        "model": "Multinomial Logistic Regression (4 priority tiers)",
        "audit_group": config.AUDIT_GROUP_COLUMN,
        "audit_group_description": config.AUDIT_GROUP_DESCRIPTION,
        "autonomy_mode": config.AUTONOMY_MODE,
        "decision_owner": config.DECISION_OWNER,
        "automated_actions_enabled": config.AUTOMATED_ACTIONS_ENABLED,
        "random_state": config.RANDOM_STATE,
        "python": platform.python_version(),
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    result_store.mark_complete("pipeline", ["test_predictions.csv", "model_comparison.csv",
                                            "model_metadata.json", "system_info.json"])
    if verbose:
        print(f"    model trained on {len(train_df):,} incidents "
              f"({model.metadata['train_seconds']}s); test incidents: {len(test_df):,}")
    return {"model": model, "train_df": train_df, "test_df": test_df, "novel_df": novel_df}


def load_system() -> dict:
    """Load the persisted model + deterministic data split (used by experiments after build)."""
    train_df, test_df, novel_df = load_data()
    return {"model": IncidentPriorityModel.load(), "train_df": train_df, "test_df": test_df,
            "novel_df": novel_df}
