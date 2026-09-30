"""Data loading, labelling and train/test split for NSL-KDD.

Each NSL-KDD record is treated as one security alert/incident. The attack name is mapped to
an attack category (standard NSL-KDD taxonomy) and then to a SOC priority tier (config).
"""
import hashlib
import urllib.request

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

import config

FEATURE_COLUMNS = [
    "duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes", "land",
    "wrong_fragment", "urgent", "hot", "num_failed_logins", "logged_in", "num_compromised",
    "root_shell", "su_attempted", "num_root", "num_file_creations", "num_shells",
    "num_access_files", "num_outbound_cmds", "is_host_login", "is_guest_login", "count",
    "srv_count", "serror_rate", "srv_serror_rate", "rerror_rate", "srv_rerror_rate",
    "same_srv_rate", "diff_srv_rate", "srv_diff_host_rate", "dst_host_count",
    "dst_host_srv_count", "dst_host_same_srv_rate", "dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate", "dst_host_srv_diff_host_rate", "dst_host_serror_rate",
    "dst_host_srv_serror_rate", "dst_host_rerror_rate", "dst_host_srv_rerror_rate",
]
RAW_COLUMNS = FEATURE_COLUMNS + ["attack_label", "difficulty"]
CATEGORICAL_COLUMNS = ["protocol_type", "service", "flag"]
NUMERIC_COLUMNS = [c for c in FEATURE_COLUMNS if c not in CATEGORICAL_COLUMNS]

# Standard NSL-KDD attack taxonomy (includes the novel attacks that appear only in KDDTest+).
ATTACK_CATEGORY = {
    "normal": "normal",
    **{a: "DoS" for a in ["back", "land", "neptune", "pod", "smurf", "teardrop", "apache2",
                          "mailbomb", "processtable", "udpstorm"]},
    **{a: "Probe" for a in ["ipsweep", "nmap", "portsweep", "satan", "mscan", "saint"]},
    **{a: "R2L" for a in ["ftp_write", "guess_passwd", "imap", "multihop", "phf", "spy",
                          "warezclient", "warezmaster", "named", "sendmail", "snmpgetattack",
                          "snmpguess", "xlock", "xsnoop", "worm"]},
    **{a: "U2R" for a in ["buffer_overflow", "loadmodule", "perl", "rootkit", "httptunnel",
                          "ps", "sqlattack", "xterm"]},
}


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_dataset() -> dict:
    """Download NSL-KDD if missing and verify checksums. Returns {file: sha256}."""
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for fname, expected in config.DATASET["sha256"].items():
        path = config.RAW_DIR / fname
        if not path.exists():
            url = config.DATASET["mirror"] + fname.replace("+", "%2B")
            print(f"    downloading {fname} from {url}")
            urllib.request.urlretrieve(url, path)
        actual = _sha256(path)
        if actual != expected:
            raise ValueError(f"Checksum mismatch for {fname}: {actual} != {expected}")
        hashes[fname] = actual
    return hashes


def load_raw(which: str = "train") -> pd.DataFrame:
    """which='train' -> KDDTrain+ (development data); 'novel' -> KDDTest+ (later, shifted data)."""
    fname = config.DATASET["train_file"] if which == "train" else config.DATASET["novel_file"]
    df = pd.read_csv(config.RAW_DIR / fname, header=None, names=RAW_COLUMNS)
    prefix = "INC" if which == "train" else "NOV"
    df.insert(0, "incident_id", [f"{prefix}-{i:06d}" for i in range(len(df))])
    return add_labels(df)


def add_labels(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["attack_category"] = df["attack_label"].map(ATTACK_CATEGORY)
    unknown = df["attack_category"].isna()
    if unknown.any():
        raise ValueError(f"Unmapped attack labels: {sorted(df.loc[unknown, 'attack_label'].unique())}")
    df["priority"] = df["attack_category"].map(config.CATEGORY_TO_PRIORITY)
    df["selected"] = df["priority"].isin(config.SELECTED_TIERS).astype(int)
    return df


def split(df: pd.DataFrame):
    """Stratified, seeded train/test split on the priority label."""
    train_df, test_df = train_test_split(
        df, test_size=config.TEST_SIZE, random_state=config.RANDOM_STATE, stratify=df["priority"])
    return train_df.reset_index(drop=True), test_df.reset_index(drop=True)


def check_required_columns(df: pd.DataFrame) -> list:
    """Returns the list of missing required columns (empty list = OK)."""
    return [c for c in FEATURE_COLUMNS + ["priority", "selected"] if c not in df.columns]


def missing_summary(df: pd.DataFrame, columns=None) -> pd.DataFrame:
    columns = columns or FEATURE_COLUMNS
    miss = df[columns].isna().sum()
    return pd.DataFrame({"feature": miss.index, "missing_count": miss.values,
                         "missing_pct": np.round(100 * miss.values / len(df), 4)})
