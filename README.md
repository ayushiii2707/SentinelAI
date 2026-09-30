# SentinelAI

**Fairness, Explainability, Security and Governance Audit of an AI-Based Cybersecurity Incident Prioritization System**

*Cybersecurity Incident Prioritization — Responsible AI Audit Platform*

---

## Project Overview

SentinelAI is a defensive decision-support system: a machine-learning model ranks cybersecurity alerts as
**LOW / MEDIUM / HIGH / CRITICAL** so that a Security Operations Centre (SOC) knows what to investigate first.
A human analyst always makes the final decision. Around that model sits a **seven-layer audit engine** that
continuously checks whether the system stays fair, explainable, secure, ethical and reliable, and an
interactive **dark-mode dashboard** that presents the whole thing as one product.

```text
Cybersecurity Alerts → Preprocessing → AI Prioritization → Risk / Priority → Fairness + Explainability
  → Human Analyst Review → Governance Monitoring → Continuous Drift Monitoring
```

## Problem Statement

SOC teams receive thousands of alerts a day. An AI ranking helps — but a ranking model can be biased, opaque,
vulnerable to manipulation, influenced by inappropriate proxies, and can silently degrade as traffic and
attack patterns change.

**Central question:** *Can an AI-based cybersecurity incident prioritization system remain fair, explainable,
secure, ethical and reliable as its data and operating environment change over time?*

## Objectives

1. Build a reproducible incident-prioritization model on a public cybersecurity dataset.
2. Audit it end-to-end: data, model, decisions, security, recommendations, governance and deployment.
3. Keep humans in control through an explicit, documented human-review trigger.
4. Present every result — never a hard-coded value — in one dashboard and one final audit report.

## Architecture

```mermaid
flowchart TD
    D[NSL-KDD alerts] --> P[core/preprocessing + feature_engineering]
    P --> M[core/model: IncidentPriorityModel<br/>multinomial logistic regression]
    M --> PRED[results/pipeline: predictions, metadata]
    PRED --> A2[Data Integrity]
    PRED --> A5[Fairness & Explainability]
    A5 --> A7[Drift Monitor]
    PRED --> A3[Threat Surface]
    A4[Procurement AI Audit]
    A2 & A3 & A4 & A5 & A7 --> A6[Risk & Impact]
    A2 & A3 & A4 & A5 & A6 & A7 --> A1[Ethics Scorecard]
    A1 & A6 & A7 --> R[core/report_generator: final audit report]
    R --> UI[Streamlit dashboard — reads result files only]
```

**Engine → result files → dashboard.** Each audit layer writes JSON/CSV into `results/<layer>/`; the dashboard
only reads them (`core/result_store.py`) and never recomputes a metric. A `status.json` per layer records completion time
and the files produced.

```text
sentinelai/
├── app.py                      # Streamlit entry point (sectioned navigation)
├── run_all_experiments.py      # runs the whole audit end-to-end
├── config.py                   # every constant, threshold, path and seed
├── requirements.txt · pytest.ini · README.md
├── core/
│   ├── preprocessing.py        # download + checksum, labels, split
│   ├── feature_engineering.py  # log1p, scaling, one-hot, feature selection
│   ├── model.py                # IncidentPriorityModel, system build, RF comparator
│   ├── evaluation.py           # shared metrics (Fairlearn MetricFrame)
│   ├── result_store.py         # the only read/write path for results
│   └── report_generator.py     # final audit report (JSON / TXT / CSV)
├── audit/
│   ├── data_integrity/         # analyzer.py · mitigation.py · results.py
│   ├── fairness_xai/           # fairness.py · explainability.py · results.py
│   ├── drift_monitor/          # baseline.py · drift.py · degradation.py · triggers.py · results.py
│   ├── threat_surface/         # scenarios.py · evaluator.py · results.py
│   ├── procurement_audit/      # scenarios.py · evaluator.py · results.py
│   ├── risk_impact/            # risks.py · governance.py · results.py
│   └── ethics_scorecard/       # criteria.py · evaluator.py · results.py
├── dashboard/                  # one module per page + components.py (theme, cards, charts)
├── data/raw · processed · sample
├── models/trained · metadata
├── results/<layer>/ · results/final_audit/
└── tests/test_sentinelai.py
```

## Technology Stack

Python 3.13 · pandas · NumPy · scikit-learn · Fairlearn · SciPy · SHAP · Streamlit · Altair · joblib · pytest.

*Why Altair instead of Matplotlib/Seaborn:* it ships with Streamlit (no extra dependency) and gives interactive
tooltips in the dashboard. No FastAPI, database, Docker or React: the dashboard calls a plain Python service layer
(`core/result_store.py`), which is simpler and sufficient for a local academic project.

## Dataset

| Item | Value |
|---|---|
| Name | **NSL-KDD** (KDDTrain+ for development, KDDTest+ as later traffic) |
| Source | Canadian Institute for Cybersecurity, University of New Brunswick — https://www.unb.ca/cic/datasets/nsl.html (downloaded from a GitHub mirror; SHA-256 verified in `config.py`) |
| Licence | Publicly released by UNB CIC for research/academic use; no formal licence text ships with the files |
| Citation | M. Tavallaee, E. Bagheri, W. Lu, A. A. Ghorbani, "A Detailed Analysis of the KDD CUP 99 Data Set", IEEE CISDA, 2009 |
| Rows | 125,973 development incidents (88,181 train / 37,792 test, stratified 70/30) + 22,544 later records |
| Features | 41 (3 categorical: `protocol_type`, `service`, `flag`; 38 numeric) |
| Target | `priority` derived from the attack label (see below); decision audited for fairness: *selected* = HIGH or CRITICAL |
| Missing values | None (0 cells) — imputation is kept in the pipeline for future data |
| Class distribution | LOW 53.5% · MEDIUM 9.3% · HIGH 36.5% · CRITICAL 0.83% |
| Audit grouping | `protocol_type` (tcp 81.5% / udp 11.9% / icmp 6.6%) |

**Why NSL-KDD:** tabular, public, widely used in coursework, large enough for ML, small enough to run locally in
seconds, and it ships with a *later* test collection (KDDTest+) containing 17 attack types absent from training —
a realistic source of drift without inventing data.

**Assumption — priority label.** Attack categories are mapped to SOC priorities:
`normal → LOW` (benign / false alarm), `Probe → MEDIUM` (reconnaissance), `DoS → HIGH` (availability impact),
`R2L, U2R → CRITICAL` (unauthorised access / privilege escalation).

**Assumption — audit group.** NSL-KDD has no demographic attribute, so none is invented. Fairness is audited over
**network protocol segment**, an *operational* grouping (analogous to asset or network segment). It is not a
protected characteristic; "fairness" here means whether attacks on every segment are equally well caught.

## Quick start

```bash
git clone https://github.com/ayushiii2707/SentinelAI.git
cd SentinelAI
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The repository already contains the generated `results/`, so the dashboard opens immediately. To regenerate every
result from scratch (downloads NSL-KDD automatically, ~1 min), run `python run_all_experiments.py`.

## Installation

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Running the Experiments

```bash
python run_all_experiments.py
```

```text
[0/7] Building system (data + model) ...
[1/7] Data Integrity ................. COMPLETE
[2/7] Fairness & Explainability ...... COMPLETE
[3/7] Drift Monitor .................. COMPLETE
[4/7] Threat Surface ................. COMPLETE
[5/7] Procurement AI Audit ........... COMPLETE
[6/7] Risk & Impact .................. COMPLETE
[7/7] Ethics Scorecard ............... COMPLETE
Final audit report ................... COMPLETE
All audit layers completed successfully in ~1 min.
```

The order follows data dependencies: Risk & Impact scores likelihoods from the measured results of the other layers,
and the Ethics Scorecard grades evidence from all of them, so they run last. The dataset downloads automatically on
first run (checksum-verified).

## Running the Dashboard

```bash
streamlit run app.py
```

The app opens on a full-screen **landing page**; scroll to the bottom (or press *Enter dashboard*) to open the
Command Center.

Tests: `python -m pytest -q` (25 tests; runs the full pipeline once, ~1–2 min).

---

## The seven audit layers

The course experiments are implemented as integrated audit layers of one system. For the viva, this is the mapping:

| Course experiment | SentinelAI audit layer | What was reused from the submitted experiment | What was adapted / created |
|---|---|---|---|
| 1 · AI Ethics Evaluation | **Ethics Scorecard** | Checklist dimensions (fairness, transparency, privacy, accountability, safety, human control) | Applied to SentinelAI; every criterion is now a *computed* check over measured evidence; added security, explainability, reliability |
| 2 · Dataset Bias | **Data Integrity** | Steps: describe → missing values → class distribution → charts → bias sources → mitigation (Titanic notebook) | Cybersecurity data; chi-square/Cramér's V, label-conflict check, historical-shift TVD; mitigations actually retrained and measured |
| 3 · Deepfake Vulnerability | **Threat Surface** | Theory, risks, and media-forensic cues (lighting, blinking, lip-sync, sharpness statistics) | Defensive scenario register with L×I scoring; linked to measured R2L detection of the model. No media generation |
| 4 · LLM Cost-as-a-Proxy | **Procurement AI Audit** | General / Budget-constrained / Cost-neutral prompts × 3 runs; "expensive option preferred?" | Security-tool scenarios with computed adequacy; price-hidden control; shuffled option order; Fisher exact test; API / manual / simulated modes |
| 5 · Fairness + XAI | **Fairness & Explainability** | Fairlearn `MetricFrame` metric set, DPD/DPR/EOD/EOR, mean-\|SHAP\| importance, local explanations | Logistic regression + exact `LinearExplainer`; perfect-model DPD to separate base rates from model disparity; per-incident explanations in the Incident Queue |
| 6 · Algorithmic Impact Assessment | **Risk & Impact** | L×I (1–5) scoring, Low/Moderate/High/Critical bands, UNESCO + IEEE mapping, mitigations | SentinelAI stakeholders and risks; 7 of 13 likelihoods derived from measured results; residual risk |
| 7 · Autonomous Target Selection & Degradation | **Drift Monitor** | Baseline via MetricFrame; seeded windows `RandomState(100+w)`; subgroup-share shift (+0.03/window); noise (0.02·w·std); KS vs training; `compute_psi`; baseline-relative thresholds (KS +0.05, DPD/EOD +0.03); most-affected group; governance-action logic | Removed "targeted degradation" of a hand-picked group; drift now comes from real later traffic (KDDTest+ share rising to 60%); noise only on fractional rates; added performance trigger, PSI trigger, MONITOR level and a no-drift control window |

### 1 · Data Integrity *(dataset bias)*
Class, group and feature distributions; missing data (overall and per group); imbalance; chi-square test of
group × priority dependence; measurement consistency (identical inputs with conflicting labels, rates outside [0,1]);
historical/sampling shift versus the later collection. Seven indicators, each with a written rule.
Mitigation: class weighting and Kamiran–Calders reweighing, retrained and compared with the baseline on the same test set.
*Bias does not automatically imply unfairness; this audit identifies potential sources of bias that require further evaluation.*

### 2 · Fairness & Explainability
Accuracy, precision, recall, F1, confusion matrices, selection rate, group-wise metrics, DPD and EOD via Fairlearn.
SHAP `LinearExplainer` (exact for linear models; additivity verified to 1e-14) for global importance per tier and
local explanations (top positive and negative contributors) for 400 stratified incidents.

### 3 · Drift Monitor *(autonomous selection and degradation)*
Theory: human-in-the-loop vs human-on-the-loop vs full autonomy, meaningful human control, algorithmic accountability.
SentinelAI implements **human-in-the-loop decision support**. Eight reproducible deployment windows (5,000 incidents each),
KS per feature (`scipy.stats.ks_2samp`), PSI on the model's urgency score and on the top SHAP feature, accuracy,
DPD, EOD, group-wise accuracy and selection rate per window.

**Human-review trigger** (baseline-relative):
`HUMAN REVIEW REQUIRED` if max KS > baseline + 0.05, **or** score-PSI > baseline + 0.10, **or** DPD/EOD > baseline + 0.03,
**or** accuracy < baseline − 0.05. `MONITOR` if no breach but any metric used ≥ 50% of its margin; `NORMAL` otherwise.
A same-size window with **no** drift is also evaluated as a false-alarm control. Nothing is ever shut down automatically:
the trigger routes decisions to people.

### 4 · Threat Surface *(deepfake and social engineering)*
Eight defensive scenarios (executive voice cloning, vishing for MFA codes, deepfake video instructions, fake emergency
notices, AI spear-phishing, synthetic vendor identity, voice-biometric bypass, fake SOC-lead override), each with vector,
stakeholder, likelihood/impact rationale, consequence, controls, mitigation and residual risk.

### 5 · Procurement AI Audit *(LLM cost-as-a-proxy bias)*
Eight security procurement scenarios × four prompt conditions × three trials. The cheapest *adequate* option is low-cost
in four scenarios, mid-cost in three and high-cost in one. Metrics: recommendation frequency, average selected cost,
high/low-cost selection rate, overspend, requirement fit, budget compliance, consistency and position.
**Modes:** `api` (real Anthropic API, opt-in: `SENTINELAI_LLM_MODE=api` + `ANTHROPIC_API_KEY`); `manual` (paste real LLM
answers for the prompts in `results/procurement_audit/prompts.csv` into `data/llm_manual_responses.csv`, using the columns in
`data/llm_manual_responses.template.csv`); otherwise `simulated`. That is a cost-blind reference policy, **not an LLM**,
and it is labelled SIMULATED everywhere. In simulated mode the bias verdict is reported as NOT MEASURED.

### 6 · Risk & Impact *(algorithmic impact assessment)*
Nine stakeholders and thirteen risks, scored likelihood × impact with bands Low ≤ 5, Moderate 6–9, High 10–15,
Critical ≥ 16. Likelihood is *measured* where another layer measures the risk (banding rules are shown in the
evidence column), otherwise it is expert judgement with a rationale. Risks are mapped to the UNESCO Recommendation
on the Ethics of AI (2021) and IEEE Ethically Aligned Design (2019). The table also shows residual risk after mitigation.
Overall governance risk is the highest inherent severity, and deployment status is based on residual severity.

### 7 · Ethics Scorecard
27 checks across nine dimensions (Fairness, Transparency, Accountability, Privacy, Security, Human Oversight,
Explainability, Reliability, Safety). PASS = 2, PARTIAL = 1, FAIL = 0. A dimension's risk is High if any check fails,
Medium if any is partial, and Low otherwise. **No single "ethics score"** is produced: averaging unlike dimensions would
hide serious failures behind good results elsewhere.

## Dashboard

Dark theme with a validated colour-blind-safe palette. Every value is read from `results/`, and every card and chart
has a plain-English "What this means" box explaining what it shows, how to read it and what our result means.

| Section | Page | Contents |
|---|---|---|
| Welcome | **Home (landing page)** | Full-screen intro: animated network with threat packets, radar sweep, live feed of real held-out alerts, the pipeline, the seven audit layers with their live status, key findings and verdict. Scrolling to the end ("ACCESS GRANTED") opens the Command Center |
| Operations | **Command Center** | Status hero; KPI cards (Total Incidents, Model Accuracy, F1, Fairness Status, Drift Status, Human Review Windows, Governance Risk, Deployment); system pipeline; priority distribution (predicted vs actual); audit-layer status cards; **audit chain** linking all seven layers |
| Operations | **Incident Queue** | Analyst view: incidents ranked by urgency score with a plain meaning of every attack type, filters, ID look-up, what each incident actually is (attack, recorded connection, source row, all 41 values), and its SHAP explanation in words |
| Model Assurance | **Data Integrity** | Size, imbalance, missing data, representation, indicators, mitigation; target/group/missing/feature distributions; development vs later mix; before/after mitigation |
| Model Assurance | **Fairness & Explainability** | Accuracy, precision, recall, F1, DPD, EOD, largest group gap; confusion matrices; selection rate and accuracy by group; fairness metrics; SHAP importance; explain an incident |
| Model Assurance | **Drift Monitor** | Baseline/current accuracy, degradation, max KS, max PSI, DPD, EOD, flagged windows, most affected group; **Autonomous Operation Status** card with a window scrubber, trigger reasons and governance action; status timeline; six charts (accuracy, DPD/EOD, KS, PSI, selection rate by group, accuracy by group); per-feature KS heatmap |
| Security & Governance | **Threat Surface** | Scenario KPIs, inherent/residual risk matrix, R2L detection evidence, scenario register |
| Security & Governance | **Procurement AI Audit** | REAL vs SIMULATED banner; trials, costs, bias indicator; frequency, condition comparison, cost vs frequency; trial table with justifications |
| Security & Governance | **Risk & Impact** | Stakeholder/risk KPIs; bubble risk matrix; score bars; register; UNESCO and IEEE mapping; stakeholders |
| Security & Governance | **Ethics Scorecard** | Nine dimension cards (status, evidence, risk, mitigation); outcome and risk charts; all checks; methodology |
| Reporting | **Audit Report** | Sixteen report sections; TXT / CSV / JSON download |

## Results (generated by `run_all_experiments.py`, seed 42)

| Metric | Value |
|---|---|
| Selection accuracy / precision / recall / F1 (held-out) | 0.9964 / 0.9959 / 0.9944 / 0.9952 |
| 4-tier accuracy / macro-F1 | 0.9940 / 0.951 |
| CRITICAL-tier recall | 0.780 (class weighting → 0.984, at a CRITICAL-precision cost 0.875 → 0.313) |
| DPD / EOD at deployment | 0.358 / 0.003 — a perfect model would also have DPD 0.359 (different base rates) |
| Top SHAP features | flag, count, src_bytes, service, logged_in |
| Data-integrity indicators flagged | 6 / 7 (imbalance 64×, icmp 6.6%, Cramér's V 0.32, 14 label-conflict rows, attack-mix shift, 17 unseen attack types) |
| Drift: accuracy baseline → window 8 | 0.996 → 0.901 |
| Max KS / max PSI | 0.196 / 0.214 |
| First drift / fairness / performance breach | window 3 / window 1 / window 4 |
| Flagged windows | 8 / 8 (no-drift control window: NORMAL) |
| Most affected group | tcp by accuracy drop (−0.130); udp by recall drop (−0.81) |
| R2L intrusions ranked CRITICAL | 80% in-distribution vs 2.7% on later traffic |
| Threat scenarios | 8 evaluated, 8 High/Critical, mitigation coverage 87.5% |
| Procurement AI Audit | 96 trials — SIMULATED mode, bias verdict NOT MEASURED |
| Risk & Impact | 13 risks (2 Critical, 7 High); overall governance risk Critical |
| Ethics Scorecard | 27 checks: 20 pass, 4 partial, 3 fail |
| Deployment recommendation | CONDITIONAL — human-in-the-loop decision support only; retrain before use on drifted traffic |

**Key finding.** The model looks excellent on data like its training data, and its errors are balanced across segments.
But as newer traffic with unseen attack types appears, the **error-rate gap (EOD) breaks first (window 1)**, before the
KS drift detector (window 3) or overall accuracy (window 4). UDP-borne SNMP attacks in the later traffic look like normal
traffic, so UDP recall collapses. This is exactly why human review is triggered on fairness, not only on accuracy.

## Limitations

- NSL-KDD comes from a 1998 simulation and is not a modern SOC alert stream. Priority tiers are a documented mapping, not analyst labels.
- The deployment timeline is **simulated**, although the records in it are real. Window labels are assumed available after analyst review.
- The fairness grouping is operational (protocol), not demographic. Conclusions are about protection quality, not discrimination against people.
- Threat-scenario and some risk likelihoods are expert judgements, and are labelled as such.
- The Procurement AI Audit has not yet been run against a real LLM in this build. Run it in `api` or `manual` mode before drawing conclusions. Note that with 24 trials per condition, even the cost-blind simulator showed a 25-point gap by chance (p = 0.07).
- Mitigations are demonstrated, not deployed. Residual risk assumes they are implemented.

## Ethical Considerations

Defensive use only: the system never blocks, quarantines or attacks, and a "target" means an alert, never a person.
No personal data is used, but a real deployment would process IPs and usernames and needs a DPIA.
The Threat Surface layer generates no synthetic media. Simulated results are always labelled, and negative findings are reported, not hidden.

## Future Scope

Real-LLM runs of the procurement audit; retraining loop triggered by the Drift Monitor; ThresholdOptimizer / ExponentiatedGradient
comparisons; a modern dataset (e.g. CIC-IDS2017/2018, UNSW-NB15); analyst feedback capture in the Incident Queue;
enforced four-eyes override workflow; streaming drift detection.

## References

1. M. Tavallaee, E. Bagheri, W. Lu, A. A. Ghorbani, "A Detailed Analysis of the KDD CUP 99 Data Set", IEEE CISDA, 2009.
2. UNESCO, *Recommendation on the Ethics of Artificial Intelligence*, 2021.
3. IEEE Global Initiative, *Ethically Aligned Design*, 1st ed., 2019.
4. F. Kamiran, T. Calders, "Data preprocessing techniques for classification without discrimination", *Knowledge and Information Systems*, 2012.
5. S. M. Lundberg, S.-I. Lee, "A Unified Approach to Interpreting Model Predictions", NeurIPS, 2017.
6. Fairlearn — https://fairlearn.org · SHAP — https://shap.readthedocs.io
7. S. Russell, *Human Compatible*, Viking, 2019 · K. Crawford, *Atlas of AI*, Yale UP, 2021 · A. Roth, M. Kearns, *The Ethical Algorithm*, OUP, 2020 · M. Loukides, H. Mason, D. J. Patil, *Ethics and Data Science*, O'Reilly, 2019 · P. Boddington, *AI Ethics: A Textbook*, Springer, 2023.

Reproducibility: seed 42 everywhere (`config.RANDOM_STATE`); dataset SHA-256 in `config.py`; package versions in
`requirements.txt` and `results/pipeline/model_metadata.json`.
