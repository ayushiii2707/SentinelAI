"""Feature engineering: which features the model uses and how they are transformed.

* Heavy-tailed counts (bytes, durations, connection counts) -> log1p, which also tames outliers.
* Rate features already lie in [0, 1] -> standard scaling only.
* Categorical features -> one-hot; rare services (< ONEHOT_MIN_FREQUENCY rows) are pooled.
* Zero-variance features in the training data are dropped (feature selection).
"""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

import config
from core.preprocessing import CATEGORICAL_COLUMNS, NUMERIC_COLUMNS

HEAVY_TAILED = [
    "duration", "src_bytes", "dst_bytes", "wrong_fragment", "urgent", "hot", "num_failed_logins",
    "num_compromised", "num_root", "num_file_creations", "num_shells", "num_access_files",
    "count", "srv_count", "dst_host_count", "dst_host_srv_count",
]
RATE_FEATURES = [c for c in NUMERIC_COLUMNS if c.endswith("_rate")]
BINARY_FEATURES = ["land", "logged_in", "root_shell", "su_attempted", "is_host_login",
                   "is_guest_login", "num_outbound_cmds"]
# Continuous features on which distribution drift (KS / PSI) is measured in Drift Monitor.
DRIFT_FEATURES = HEAVY_TAILED + RATE_FEATURES


def log1p_nonneg(x):
    return np.log1p(np.clip(x, 0, None))


def select_features(train_df) -> dict:
    """Drop numeric features that are constant in the training data."""
    constant = [c for c in NUMERIC_COLUMNS if train_df[c].nunique() <= 1]
    return {
        "heavy": [c for c in HEAVY_TAILED if c not in constant],
        "other_numeric": [c for c in NUMERIC_COLUMNS if c not in HEAVY_TAILED and c not in constant],
        "categorical": list(CATEGORICAL_COLUMNS),
        "dropped_constant": constant,
    }


def build_preprocessor(feature_groups: dict) -> ColumnTransformer:
    heavy = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("log1p", FunctionTransformer(log1p_nonneg, feature_names_out="one-to-one")),
        ("scale", StandardScaler()),
    ])
    other = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    cat = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="infrequent_if_exist",
                                 min_frequency=config.ONEHOT_MIN_FREQUENCY, sparse_output=False)),
    ])
    return ColumnTransformer([
        ("heavy", heavy, feature_groups["heavy"]),
        ("num", other, feature_groups["other_numeric"]),
        ("cat", cat, feature_groups["categorical"]),
    ], verbose_feature_names_out=True)


def original_feature(transformed_name: str, categorical=CATEGORICAL_COLUMNS) -> str:
    """Map 'cat__service_http' / 'heavy__src_bytes' back to its source column."""
    _, name = transformed_name.split("__", 1)
    for c in categorical:
        if name.startswith(c + "_"):
            return c
    return name
