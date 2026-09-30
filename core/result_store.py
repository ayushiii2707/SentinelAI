"""Read/write structured experiment results (JSON + CSV) under results/<experiment>/.

Experiments only ever WRITE through this module; the dashboard only READS through it.
"""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import config


class ResultsNotFound(FileNotFoundError):
    """Raised when the dashboard asks for results that have not been generated yet."""


def _dir(experiment: str) -> Path:
    d = config.RESULTS_DIR / experiment
    d.mkdir(parents=True, exist_ok=True)
    return d


def _clean(obj):
    """Make numpy / pandas values JSON-serialisable; NaN/inf become None."""
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        return None if math.isnan(v) or math.isinf(v) else v
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (pd.Series,)):
        return _clean(obj.to_dict())
    if isinstance(obj, Path):
        return str(obj)
    return obj


def save_json(experiment: str, name: str, data) -> Path:
    path = _dir(experiment) / f"{name}.json"
    path.write_text(json.dumps(_clean(data), indent=2, ensure_ascii=False))
    return path


def save_csv(experiment: str, name: str, df: pd.DataFrame) -> Path:
    path = _dir(experiment) / f"{name}.csv"
    df.to_csv(path, index=False)
    return path


def save_text(experiment: str, name: str, text: str) -> Path:
    path = _dir(experiment) / name
    path.write_text(text)
    return path


def load_json(experiment: str, name: str):
    path = config.RESULTS_DIR / experiment / f"{name}.json"
    if not path.exists():
        raise ResultsNotFound(path)
    return json.loads(path.read_text())


def load_csv(experiment: str, name: str) -> pd.DataFrame:
    path = config.RESULTS_DIR / experiment / f"{name}.csv"
    if not path.exists():
        raise ResultsNotFound(path)
    return pd.read_csv(path)


def exists(experiment: str, name: str, ext: str = "json") -> bool:
    return (config.RESULTS_DIR / experiment / f"{name}.{ext}").exists()


def mark_complete(experiment: str, files: list, notes: str = "") -> None:
    """Write a status manifest; the overview page uses it for the audit-status cards."""
    save_json(experiment, "status", {
        "experiment": experiment,
        "status": "COMPLETE",
        "completed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": sorted(files),
        "notes": notes,
    })


def status(experiment: str) -> dict:
    try:
        return load_json(experiment, "status")
    except ResultsNotFound:
        return {"experiment": experiment, "status": "NOT RUN", "completed_at": None, "files": []}
