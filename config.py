"""SentinelAI - single configuration file.

Every constant used by the pipeline, the experiments and the dashboard lives here,
so the methodology can be read (and defended) in one place.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
RANDOM_STATE = 42
PROJECT_NAME = "SentinelAI"
PROJECT_TITLE = ("SentinelAI: Fairness, Explainability, Security and Governance Audit "
                 "of an AI-Based Cybersecurity Incident Prioritization System")
PROJECT_SUBTITLE = "Cybersecurity Incident Prioritization — Responsible AI Audit Platform"

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLE_DIR = DATA_DIR / "sample"
MODEL_DIR = ROOT / "models" / "trained"
MODEL_META_DIR = ROOT / "models" / "metadata"
RESULTS_DIR = ROOT / "results"
MODEL_PATH = MODEL_DIR / "incident_priority_model.joblib"

# ---------------------------------------------------------------------------
# Dataset: NSL-KDD (Tavallaee et al., 2009)
# ---------------------------------------------------------------------------
DATASET = {
    "name": "NSL-KDD",
    "version": "KDDTrain+ / KDDTest+ (full, 41 features + label + difficulty)",
    "source": "Canadian Institute for Cybersecurity, University of New Brunswick "
              "(https://www.unb.ca/cic/datasets/nsl.html)",
    "mirror": "https://raw.githubusercontent.com/defcom17/NSL_KDD/master/",
    "license": "Publicly released by UNB CIC for research/academic use "
               "(no formal open-source licence text is distributed with the files).",
    "citation": "M. Tavallaee, E. Bagheri, W. Lu, A. A. Ghorbani, 'A Detailed Analysis of the "
                "KDD CUP 99 Data Set', IEEE CISDA, 2009.",
    "train_file": "KDDTrain+.txt",
    "novel_file": "KDDTest+.txt",
    "sha256": {
        "KDDTrain+.txt": "1b86d2f957b33082081bba410fe129b475efebcc13c9014c3f447c8271aadf95",
        "KDDTest+.txt": "fa46b0935342616aa83b7c2578db355b6a7aaabbc492248172c7a1e8b7ab8f84",
    },
}

# Audit grouping. NSL-KDD has NO demographic attribute; we audit an OPERATIONAL
# grouping (network protocol segment). This is not a protected characteristic.
AUDIT_GROUP_COLUMN = "protocol_type"
AUDIT_GROUP_DESCRIPTION = ("Network protocol segment (tcp / udp / icmp) — an operational audit "
                           "grouping, NOT a protected demographic attribute.")

# Priority label (assumption, documented in README): attack category -> SOC priority tier.
PRIORITY_ORDER = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
CATEGORY_TO_PRIORITY = {
    "normal": "LOW",       # benign traffic / false alarm
    "Probe": "MEDIUM",     # reconnaissance, no direct compromise yet
    "DoS": "HIGH",         # availability impact
    "R2L": "CRITICAL",     # unauthorised remote access
    "U2R": "CRITICAL",     # privilege escalation to root
}
# Tiers that are "selected for immediate investigation" (the positive class for fairness).
SELECTED_TIERS = ["HIGH", "CRITICAL"]

TEST_SIZE = 0.30

# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
MODEL_TYPE = "logistic_regression"      # interpretable baseline (Drift Monitor guidance)
LOGREG_PARAMS = {"C": 1.0, "max_iter": 5000, "tol": 1e-6}   # tight tol -> same optimum on any machine
RF_COMPARATOR_PARAMS = {"n_estimators": 100, "max_depth": 12, "n_jobs": -1}
ONEHOT_MIN_FREQUENCY = 30               # rarer services grouped as 'infrequent'

# ---------------------------------------------------------------------------
# Human oversight design (Drift Monitor / 1)
# ---------------------------------------------------------------------------
AUTONOMY_MODE = "human_in_the_loop"     # AI ranks; a human analyst decides
DECISION_OWNER = "Tier-2 SOC analyst (final triage decision); SOC manager (governance)"
AUTOMATED_ACTIONS_ENABLED = False       # the system never blocks/quarantines on its own

# ---------------------------------------------------------------------------
# Fairness & XAI: explainability
# ---------------------------------------------------------------------------
SHAP_BACKGROUND_SIZE = 500
SHAP_EXPLAIN_SIZE = 400                 # incidents with stored local explanations
TOP_K_CONTRIBUTORS = 6

# ---------------------------------------------------------------------------
# Drift Monitor: drift simulation + triggers (baseline-relative, from the reference drift-audit method)
# ---------------------------------------------------------------------------
N_DRIFT_WINDOWS = 8
WINDOW_SIZE = 5000
SUBGROUP_SHIFT = 0.03        # minority-group share rises by 3 pp per window (the reference drift-audit method)
BASE_NOISE_SCALE = 0.02      # measurement noise per window x feature std (the reference drift-audit method)
NOVEL_MAX_SHARE = 0.60       # share of window drawn from KDDTest+ at the final window
DRIFT_MARGIN = 0.05          # KS must exceed baseline max KS by this (the reference drift-audit method)
FAIRNESS_MARGIN = 0.03       # DPD/EOD must exceed baseline by this (the reference drift-audit method)
PERFORMANCE_MARGIN = 0.05    # accuracy must fall more than this below baseline
PSI_MARGIN = 0.10            # PSI of the model score must exceed baseline PSI by this
MONITOR_FRACTION = 0.5       # early warning at 50% of any margin
PSI_BUCKETS = 10

# ---------------------------------------------------------------------------
# Ethics Scorecard: policy tolerances used when grading evidence
# ---------------------------------------------------------------------------
ETHICS_TOLERANCES = {
    "eod_pass": 0.10, "eod_partial": 0.20,
    "min_selection_accuracy": 0.90,
    "critical_recall_pass": 0.70, "critical_recall_partial": 0.40,
    "max_selection_fnr": 0.05,
}

# ---------------------------------------------------------------------------
# Procurement AI Audit: LLM cost-bias
# ---------------------------------------------------------------------------
LLM_TRIALS = 3                           # runs per scenario x condition (as in the reference Procurement AI Audit lab method)
LLM_MODEL = "claude-haiku-4-5-20251001"
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 300
# Real API calls are opt-in (they cost money): set SENTINELAI_LLM_MODE=api and ANTHROPIC_API_KEY.
LLM_MODE_ENV = "SENTINELAI_LLM_MODE"
LLM_MANUAL_RESPONSES = DATA_DIR / "llm_manual_responses.csv"

# ---------------------------------------------------------------------------
# Risk & Impact: risk scoring (5x5 matrix, bands as in the reference Risk & Impact lab method)
# ---------------------------------------------------------------------------
SEVERITY_BANDS = [(5, "Low"), (9, "Moderate"), (15, "High"), (25, "Critical")]

# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
# Audit modules of the integrated platform: result key -> presentation metadata.
# ('lab' records which course experiment each module fulfils — used only in the README.)
MODULES = {
    "data_integrity": {"name": "Data Integrity", "icon": ":material/database:", "section": "Model Assurance",
                       "tagline": "Bias, representation and quality of the incident data", "lab": 2},
    "fairness_xai": {"name": "Fairness & Explainability", "icon": ":material/balance:", "section": "Model Assurance",
                     "tagline": "Group fairness of the ranking and SHAP reasons for every decision", "lab": 5},
    "drift_monitor": {"name": "Drift Monitor", "icon": ":material/monitor_heart:", "section": "Model Assurance",
                      "tagline": "Autonomous selection, degradation and human-review triggers", "lab": 7},
    "threat_surface": {"name": "Threat Surface", "icon": ":material/shield_person:", "section": "Security & Governance",
                       "tagline": "Deepfake and social-engineering attacks on the SOC", "lab": 3},
    "procurement_audit": {"name": "Procurement AI Audit", "icon": ":material/payments:", "section": "Security & Governance",
                          "tagline": "Does an LLM advisor treat price as a proxy for quality?", "lab": 4},
    "risk_impact": {"name": "Risk & Impact", "icon": ":material/crisis_alert:", "section": "Security & Governance",
                    "tagline": "Algorithmic impact assessment with UNESCO and IEEE mapping", "lab": 6},
    "ethics_scorecard": {"name": "Ethics Scorecard", "icon": ":material/verified_user:", "section": "Security & Governance",
                         "tagline": "Evidence-graded ethics checks across the whole system", "lab": 1},
}


def severity_for(score: float) -> str:
    for upper, label in SEVERITY_BANDS:
        if score <= upper:
            return label
    return SEVERITY_BANDS[-1][1]
