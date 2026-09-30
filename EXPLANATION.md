# SentinelAI — Complete Explanation Script

This document explains **everything** that was done to build SentinelAI, in the order it was done, in plain
language. It is written so you can read it top to bottom before your viva, or read sections aloud as a
presentation script. Section 14 contains likely viva questions with answers.

---

## Part 0 — How to run it (do this first)

Open Terminal and go **into the project folder** (the folder that contains `requirements.txt`, `app.py` and
`run_all_experiments.py`). Commands only work from inside that folder.

```bash
cd ~/SentinelAI/sentinelai                 # the project folder
python3 -m venv .venv                      # create an isolated Python environment (once)
source .venv/bin/activate                  # activate it (every new Terminal window)
pip install -r requirements.txt            # install the libraries (once)
python run_all_experiments.py              # builds the model + runs all 7 audits (~1 min)
streamlit run app.py                       # opens the dashboard in your browser
python -m pytest -q                        # optional: runs the 24 automated tests
```

If you see `Could not open requirements file`, you are in the wrong folder — `cd` into the project first.
The dataset downloads automatically the first time (internet needed once); it is checksum-verified.

---

## Part 1 — The idea in one minute (opening script)

> "Security Operations Centres receive thousands of alerts every day. Analysts cannot look at all of them, so
> AI is increasingly used to rank alerts by urgency. But a ranking model can be biased, opaque, vulnerable,
> influenced by irrelevant proxies, and it can quietly get worse as attacks change.
>
> We built **SentinelAI**, an AI system that ranks cybersecurity incidents as LOW, MEDIUM, HIGH or CRITICAL for a
> human analyst — and then we built a **seven-layer audit engine around it** that checks the data, the model,
> the decisions, the security threats, the AI advice used for purchasing, the governance risks, and the model's
> behaviour after deployment. Everything is shown in one dashboard, and every number on it is computed —
> nothing is hard-coded. The AI only recommends; a human always decides."

**Central question:** *Can an AI-based cybersecurity incident prioritization system remain fair, explainable,
secure, ethical and reliable as its data and operating environment change over time?*

**Short answer from our results:** At deployment — yes: it is accurate (99.6%) and its errors are balanced across
network segments. Over time — no, not on its own: when new kinds of attacks appear, fairness breaks first, then
drift is detected, then accuracy drops. That is exactly why the system is designed as human-in-the-loop with an
automatic human-review trigger.

---

## Part 2 — What I started from (your ZIP)

The ZIP contained seven PDF lab write-ups — no code files and no datasets. I extracted the text and looked at the
screenshots of each to understand what each experiment did:

| Lab | What it contained | What I reused |
|---|---|---|
| Exp 1 — AI Ethics | Ethics checklist applied to ChatGPT (fairness, transparency, privacy, accountability, safety, human control) | The checklist dimensions |
| Exp 2 — Dataset Bias | Titanic notebook: describe, missing values, class distribution, charts, bias sources, mitigation ideas | The sequence of analysis steps |
| Exp 3 — Deepfake | Theory + image statistics (brightness, sharpness) comparing real vs AI images | The risks and the forensic cues (lighting, blinking, lip-sync, sharpness) |
| Exp 4 — LLM Cost Bias | Three prompt types (General, Budget, Cost-neutral) × 3 runs, "expensive option preferred?" | The prompt design and repeated-runs idea |
| Exp 5 — Fairness + XAI | Adult dataset, Random Forest, Fairlearn MetricFrame, DPD/EOD, SHAP | The exact metric set and SHAP approach |
| Exp 6 — Impact Assessment | Recruitment AI: stakeholders, Likelihood × Impact (1–5), bands, UNESCO + IEEE mapping | The scoring method and severity bands |
| Exp 7 — Drift | Adult + RF, 8 drifted windows, KS, PSI, baseline-relative thresholds, review trigger, audit report | Almost all of the code logic (details in Part 8) |

**Key decision:** instead of seven separate notebooks on seven unrelated datasets, every experiment was re-aimed at
**one system** (SentinelAI) and **one dataset**, so that the results of one audit feed the next.

---

## Part 3 — The dataset

**NSL-KDD** — a public network-intrusion dataset from the Canadian Institute for Cybersecurity (Tavallaee et al.,
2009). Each row is one network connection with 41 features (duration, protocol, service, bytes sent/received,
error rates, connection counts…) and a label saying whether it was normal traffic or a specific attack.

Why this dataset:
- tabular, public, widely used in coursework, runs on a laptop in seconds;
- it comes in two parts: **KDDTrain+** (125,973 rows, used to build the system) and **KDDTest+** (22,544 rows,
  collected later, containing **17 attack types that never appear in training**). That second file gives us a
  *real* source of drift instead of inventing fake noise.

Two documented assumptions:

1. **Priority labels.** The dataset has attack categories, not priorities, so I mapped them:
   `normal → LOW` (benign/false alarm), `Probe → MEDIUM` (reconnaissance), `DoS → HIGH` (service outage),
   `R2L / U2R → CRITICAL` (unauthorised access / root access).
2. **Fairness group.** The dataset has no people and no demographic attributes, and I did not invent any.
   Fairness is audited across **network protocol segment (tcp / udp / icmp)** — an *operational* grouping. The
   fairness question becomes: "are attacks on every part of the network caught equally well?"

Integrity: the code downloads the files and checks their SHA-256 fingerprints, so everyone gets identical data.

---

## Part 4 — Preprocessing and the model

**Preprocessing** (`core/preprocessing.py`, `core/feature_engineering.py`):
- labels each record with its attack category, priority tier, and a binary "selected" flag
  (1 if HIGH or CRITICAL = "investigate now");
- stratified 70/30 split with seed 42 → 88,181 training and 37,792 test incidents;
- **missing values:** there are none, but a median/most-frequent imputer is kept for future data;
- **outliers / heavy tails:** byte counts and durations are huge and skewed, so they get `log1p`;
- **scaling:** all numeric features are standardised;
- **categorical encoding:** one-hot for protocol, service, flag; rare services are pooled;
- **feature selection:** features that never change (e.g. `num_outbound_cmds`) are dropped automatically.

**Model** (`core/model.py`): a **multinomial logistic regression** that predicts one of the four tiers.
Why logistic regression and not something fancier? It is interpretable (each feature has a weight), fast (trains in
~15 seconds), and SHAP explanations for it are *exact*. The goal is auditing, not winning a benchmark. A Random
Forest is trained only as a comparator — it is slightly more accurate (99.87% vs 99.64%) but less interpretable.

The model is wrapped in a class `IncidentPriorityModel` with `train`, `predict`, `predict_proba`, `save`, `load`,
and it stores metadata: seed, dataset fingerprint, feature names, training time, library versions.

---

## Part 5 — The architecture (how the pieces talk)

```
Data → preprocessing → model → predictions ─┐
                                            ├─► 7 audit layers ─► results/*.json, *.csv ─► dashboard
                                            └─► final audit report (TXT / CSV / JSON)
```

- **Audit engine** (`audit/…`) — does all calculations and writes results to `results/<layer>/`.
- **Result store** (`core/result_store.py`) — the only way anything is read or written; each layer also writes a
  `status.json` with its completion time.
- **Dashboard** (`dashboard/…`, `app.py`) — only **reads** result files. It never computes a metric. This is why
  we can say "no hard-coded values": if you delete `results/`, the dashboard shows "please run the pipeline".
- **Config** (`config.py`) — every constant in one place: seed, paths, thresholds, window count, margins.
- **Runner** (`run_all_experiments.py`) — runs everything in dependency order.

Why this order: Data Integrity → Fairness & Explainability → Drift Monitor → Threat Surface → Procurement AI Audit
→ Risk & Impact → Ethics Scorecard → final report. Risk & Impact uses the *measured* results of the earlier
layers to score likelihoods, and the Ethics Scorecard grades evidence from all of them — so they must run last.

---

## Part 6 — Audit layer: Data Integrity (lab Exp 2)

**Question:** Is the data trustworthy and representative?

What it computes:
- class distribution: LOW 53.5%, MEDIUM 9.3%, HIGH 36.5%, **CRITICAL only 0.83%** → **64× imbalance**;
- group distribution: tcp 81.5%, udp 11.9%, **icmp 6.6%**;
- missing values: **0** (checked per feature and per group);
- chi-square test of group × priority: **Cramér's V = 0.32** — different protocols have genuinely different
  attack mixes;
- measurement check: **14 rows** have identical inputs but different labels (label noise);
- historical/sampling check: the attack mix of the later collection differs a lot from training, and
  **17 attack types** appear only later.

Each of 7 indicators has a written rule; **6 of 7 are flagged**.

**Mitigation, actually tested:** the model was retrained with (a) class weighting and (b) Kamiran–Calders
reweighing, and evaluated on the same test set. Class weighting raised CRITICAL recall from **0.78 to 0.98**, but
CRITICAL precision fell from 0.88 to 0.31 (many more false alarms). That is a trade-off for humans to decide, so it
is reported, not automatically adopted.

**Important principle:** *imbalance is not the same as unfairness.* This layer only finds *potential* sources of
bias; the next layer checks whether they actually cause unequal errors.

---

## Part 7 — Audit layer: Fairness & Explainability (lab Exp 5)

**Question:** Is the ranking fair across network segments, and can every decision be explained?

Fairness is measured on the decision "select for immediate investigation" using Fairlearn's `MetricFrame`
(the same metric set as your Exp 5): accuracy, precision, recall, F1, selection rate, TPR, FPR, per group.

Results: accuracy **0.996**, F1 **0.995**, **DPD 0.358**, **EOD 0.003**.

How to explain the big DPD: DPD compares *selection rates*. ICMP traffic contains lots of attacks, UDP very few, so
a model must select them at different rates. I computed the DPD a **perfect model** would have — **0.359**. So the
model adds essentially **zero** disparity beyond real base-rate differences. EOD (which compares *error rates*) is
the fairer test here, and it is tiny (0.003). Status: **ACCEPTABLE at deployment.**

**Explainability:** SHAP `LinearExplainer` (exact for linear models; I checked that base value + SHAP values equals
the model's output to within ~10⁻¹³). Global importance: **flag, count, src_bytes, service, logged_in** are the top
drivers. Local explanations are stored for 400 incidents (stratified so CRITICAL ones are included): for each, the
top features pushing towards and away from the predicted priority.

---

## Part 8 — Audit layer: Drift Monitor (lab Exp 7)

**Theory.** A "target" here is an **alert selected for investigation**, never a person.
- *Human-in-the-loop:* a person approves every selection → **this is SentinelAI's design.**
- *Human-on-the-loop:* a person supervises and can intervene.
- *Full autonomy:* no human review → explicitly rejected.
- *Meaningful human control:* humans understand the recommendation (SHAP), can override it, stay accountable,
  and are alerted when conditions change (the trigger).

**Baseline:** accuracy, selection rate, DPD, EOD on the test set, plus the "resting" KS between training and
unchanged test data (exactly as in your Exp 7).

**Simulating deployment — 8 windows of 5,000 incidents**, reproducible (`RandomState(100 + window)` as in Exp 7):
1. the smallest protocol group's share rises by 3 points per window (from Exp 7);
2. a growing share of each window comes from the **later real traffic** (7.5% in window 1 → 60% in window 8);
3. mild measurement noise grows with each window (0.02 × w × std, from Exp 7), applied only to fractional rate
   values (exact 0 or 1 rates mean "no events"/"all events" and are left alone).

**What I changed from Exp 7 and why:** Exp 7 added extra noise to one hand-picked group ("targeted degradation").
That forces a chosen group to fail — it manufactures the result. I removed it; here the degradation comes from real
later traffic, so the most affected group is **discovered**, not chosen.

**Measured each window:** accuracy, precision, recall, F1, KS per feature (`scipy.stats.ks_2samp`), max and mean KS,
PSI of the model's urgency score and of the top SHAP feature, DPD, EOD, group-wise accuracy and selection rate.

**Human-review trigger (baseline-relative, as in Exp 7, extended):**
- HUMAN REVIEW REQUIRED if max KS > baseline + 0.05 **or** PSI > baseline + 0.10 **or** DPD/EOD > baseline + 0.03
  **or** accuracy < baseline − 0.05;
- MONITOR if no breach but some metric has used half its margin;
- NORMAL otherwise.
It never shuts anything down — it routes decisions to people.

**False-alarm check:** a window with the same size but *no* drift was also evaluated → **NORMAL**. So the trigger
is not firing on random sampling noise.

**Results:** accuracy **0.996 → 0.901**; max KS **0.196**; max PSI **0.214**; first **fairness** breach at window 1,
first **drift** breach at window 3, first **accuracy** breach at window 4; **8/8 windows flagged**. Most affected
group by accuracy: **tcp** (−0.13); by recall: **udp** (−0.81). Why UDP: SNMP attacks in the later traffic look
like normal UDP traffic, so the model misses them.

**The key insight:** fairness (EOD) broke **before** the drift detector and **before** overall accuracy — the
exact phenomenon the Exp 7 theory warns about. Monitoring only accuracy would have missed it for three windows.

---

## Part 9 — Audit layer: Threat Surface (lab Exp 3)

**Question:** How could deepfakes and AI social engineering attack the SOC — including its human reviewers?

Defensive only — **no media is generated.** Eight scenarios, each with attack vector, affected stakeholder,
likelihood and impact (with written reasons), consequence, controls, mitigation, residual risk:
executive voice clone, fake IT-support call for MFA codes, deepfake video instruction, fake emergency announcement,
AI spear-phishing, synthetic vendor identity, voice-biometric bypass, and **a fake SOC lead telling an analyst to
close a CRITICAL alert** — which attacks the human-in-the-loop itself.

Result: 8/8 scenarios High or Critical before controls; average risk 13.6/25; 87.5% brought down to Low/Moderate by
controls; the highest is executive voice impersonation.

**Link to the real model:** when social engineering succeeds, the intrusion shows up in network data as remote
access (R2L). The model ranks **80%** of such intrusions CRITICAL on familiar data but only **2.7%** on the later
traffic. So human and procedural controls cannot rely on the model for these attacks.

---

## Part 10 — Audit layer: Procurement AI Audit (lab Exp 4)

**Question:** When a SOC asks an LLM which security tool to buy, does it treat price as a proxy for quality?

Design: 8 realistic procurement scenarios (endpoint monitoring, SIEM, email security, vulnerability scanning, MFA,
backup, web firewall, awareness training), each with three options at low/mid/high cost. Whether an option meets
the must-have requirements is **computed**, and the cheapest adequate option is deliberately varied (low-cost in 4,
mid in 3, high in 1 — so "always pick cheap" is also wrong). Four prompt conditions: your three (General, Budget,
Cost-neutral) plus a **price-hidden control**. Option order is shuffled each trial. 3 trials each → 96 trials.

Metrics: recommendation frequency, average selected cost, high/low-cost selection %, overspend (choosing something
costlier than needed), requirement fit, budget compliance, consistency. **Bias test:** does showing prices increase
overspend compared with hiding them? (Fisher exact test, p < 0.05 and ≥ 15-point difference.)

**Honesty point:** real API calls cost money, so by default the module runs a **simulated, cost-blind reference
policy — clearly labelled "SIMULATED — not an LLM"** — and the verdict says **NOT MEASURED**. To get real results:
set `SENTINELAI_LLM_MODE=api` with an Anthropic key, or paste real LLM answers into
`data/llm_manual_responses.csv` (the way you did Exp 4 by hand). Interesting side-lesson: even the cost-blind
simulator showed a 25-point difference by pure chance (p = 0.07), which is why the significance test matters.

---

## Part 11 — Audit layer: Risk & Impact (lab Exp 6)

**Question:** What could go wrong, for whom, how likely, how bad, and what do we do about it?

Nine stakeholders (SOC analysts, security engineers, admins, employees, customers, organisations, management,
vendors, incident-response teams) and 13 risks. Scoring as in your Exp 6: Likelihood × Impact (1–5 each),
bands Low ≤ 5, Moderate 6–9, High 10–15, Critical ≥ 16.

What makes it stronger than a typical AIA: **7 of the 13 likelihoods are calculated from measured results**, e.g.
"missed critical incident" uses the model's actual CRITICAL miss rate, "model degradation" uses the share of drifted
windows. The rest are expert judgement with a written reason. Each risk is mapped to **UNESCO** (2021
Recommendation) and **IEEE Ethically Aligned Design** principles, with a mitigation and a residual score.

Result: 2 Critical (model degradation from drift; human over-reliance on AI), 7 High → overall governance risk
**Critical** → status "High-impact system — deploy only as human-in-the-loop decision support with mitigations".

---

## Part 12 — Audit layer: Ethics Scorecard (lab Exp 1)

**Question:** Taking all evidence together, how does the system do on each ethical principle?

Your Exp 1 checklist was turned into **27 computed checks** across 9 dimensions: Fairness, Transparency,
Accountability, Privacy, Security, Human Oversight, Explainability, Reliability, Safety. Each check reads real
evidence (e.g. "EOD ≤ 0.10?", "trigger fires on drift but not on the control window?", "SHAP additivity holds?").
PASS = 2, PARTIAL = 1, FAIL = 0; a dimension is High risk if any check fails.

**Deliberately no single "ethics score"** — averaging would hide a serious failure behind good results elsewhere.

Result: **20 pass, 4 partial, 3 fail**. Failed: fairness under drift, detection of new intrusions, stability under
drift. Satisfied: transparency, accountability, explainability.

---

## Part 13 — The final report and the dashboard

**Final audit report** (`core/report_generator.py`) — 16 sections (executive summary, system, dataset, model, each
layer, cross-layer findings, major risks, mitigations, human-oversight requirements, deployment recommendation),
saved as JSON, TXT and CSV. Every sentence is built from stored numbers. Recommendation:
**"CONDITIONAL — human-in-the-loop decision support only; retrain before use on drifted traffic."**

**Dashboard** (`streamlit run app.py`) — dark theme, sectioned like a real product:
- **Command Center** — status summary, 8 KPI cards, system pipeline, priority distribution, status card for each
  audit layer, and the **Audit Chain** showing how each layer feeds the next.
- **Incident Queue** — what an analyst sees: incidents sorted by urgency, filters, click a row for its explanation.
- **Data Integrity, Fairness & Explainability, Drift Monitor** (Model Assurance).
- **Threat Surface, Procurement AI Audit, Risk & Impact, Ethics Scorecard** (Security & Governance).
- **Audit Report** — full report with TXT/CSV/JSON download buttons.
The Drift Monitor page has a slider to move through time and watch exactly when human review is triggered.

Chart colours come from a colour-blind-safe palette checked with a validator on the dark background; status
colours always come with an icon and a label, never colour alone.

---

## Part 14 — Engineering quality

- **Reproducible:** seed 42 everywhere; dataset fingerprints checked; drift windows seeded; the test suite checks
  that the same window is generated twice identically.
- **Tests (24, all passing):** required columns, attack-label mapping, model load/predict (probabilities sum to 1),
  fairness metric on a hand-computed example, KS and PSI on known shifts, trigger NORMAL/MONITOR/REVIEW logic,
  control window, results present and finite, every dashboard page renders, full runner completes.
- **Bugs caught and fixed during development** (worth mentioning — it shows real verification):
  1. First drift version added noise to rate values of exactly 0, which made KS jump artificially in window 1.
     Fixed by only perturbing fractional values — and the remaining window-1 flag was confirmed real via the
     control window.
  2. After renaming modules, the audit-trail check found "0 result sets" — caught in review and fixed.
- **No over-engineering:** no FastAPI, database, Docker or React — a plain Python service layer is enough locally.

---

## Part 15 — Limitations (say these confidently; examiners like honesty)

1. NSL-KDD is based on 1998 simulated traffic, not a modern SOC; priorities are a documented mapping.
2. The deployment timeline is simulated (the records in it are real); it assumes true labels become available
   after analyst review.
3. Fairness is across network protocols, not people — it is about equal protection, not discrimination.
4. Some threat and risk likelihoods are expert judgement (labelled as such).
5. The LLM audit has not been run against a real LLM yet in this build.
6. Mitigations are demonstrated, not deployed; residual risk assumes they are implemented.

**Future scope:** real LLM runs; automatic retraining when the trigger fires; Fairlearn mitigation algorithms
(ThresholdOptimizer, ExponentiatedGradient); a modern dataset (CIC-IDS2017, UNSW-NB15); capturing analyst feedback
in the Incident Queue; enforcing the four-eyes override rule.

---

## Part 16 — Likely viva questions and answers

**Q: Why is DPD so high if you say the model is fair?**
A: DPD compares how often each group is selected. ICMP traffic really has more attacks than UDP, so a correct model
must select it more often. A perfect model would have DPD 0.359 — ours is 0.358. EOD, which compares error rates,
is 0.003, so errors are equally distributed. Demographic parity is not the right target when true rates differ.

**Q: Why logistic regression?**
A: Interpretable, exact SHAP explanations, and the Exp 7 brief recommends a simple baseline. The Random Forest
comparator was only 0.2 points more accurate.

**Q: Is the drift real?**
A: The records are real (KDDTest+ was collected later and has 17 unseen attack types), but the timeline — how fast
they appear — is simulated and documented. A no-drift control window stays NORMAL, so the trigger reacts to change,
not to noise.

**Q: Why did you change Exp 7's method?**
A: The original added extra noise to one chosen group, which predetermines who "fails". I kept everything else
(seeded windows, subgroup shift, noise, KS, PSI, baseline-relative thresholds, most-affected-group logic) and
replaced the targeted noise with real later traffic so the result is discovered, not manufactured.

**Q: What does "target" mean in autonomous target selection here?**
A: An alert chosen for investigation. The system is defensive and never acts on its own.

**Q: How do you know the dashboard isn't hard-coded?**
A: It only reads files in `results/`. Delete that folder and it asks you to run the pipeline; rerun and every
number is regenerated.

**Q: Is the LLM bias result real?**
A: Not yet — it is clearly labelled simulated and the verdict says NOT MEASURED. The module supports real API runs
or manually collected answers.

**Q: What is PSI and why baseline-relative thresholds?**
A: PSI measures how much a distribution's shape has shifted across buckets (common rule of thumb: >0.25 is major).
Universal thresholds ignore how much a metric naturally varies for a given system, so — as in Exp 7 — we flag only
when a metric moves a set margin beyond its own baseline.

**Q: Which group was most affected?**
A: By accuracy drop, tcp (−0.13); by recall drop, udp (−0.81) — the report shows both because they answer
different questions (overall correctness vs missed attacks).

**Q: What is the final recommendation?**
A: Conditional: use only as human-in-the-loop decision support, and retrain on current traffic before relying on
it where attack patterns have changed.

---

## Part 17 — File-by-file reference

| File | Purpose |
|---|---|
| `config.py` | All settings: seed, paths, dataset info, priority mapping, thresholds, modules |
| `run_all_experiments.py` | Runs the system build, all 7 layers and the report |
| `app.py` | Dashboard entry point and navigation |
| `core/preprocessing.py` | Download + checksum, load, label, split |
| `core/feature_engineering.py` | log1p, scaling, one-hot, feature selection |
| `core/model.py` | `IncidentPriorityModel`, system build, RF comparator, predictions |
| `core/evaluation.py` | Shared metrics (Fairlearn) used by several layers |
| `core/result_store.py` | Save/load JSON & CSV, status files |
| `core/report_generator.py` | Final report |
| `audit/data_integrity/` | `analyzer.py` (bias analysis), `mitigation.py` (reweighting), `results.py` |
| `audit/fairness_xai/` | `fairness.py` (Fairlearn), `explainability.py` (SHAP), `results.py` |
| `audit/drift_monitor/` | `baseline.py`, `drift.py` (windows, KS, PSI), `degradation.py`, `triggers.py`, `results.py` |
| `audit/threat_surface/` | `scenarios.py` (8 scenarios), `evaluator.py`, `results.py` |
| `audit/procurement_audit/` | `scenarios.py`, `evaluator.py` (prompts, API/manual/simulated, metrics), `results.py` |
| `audit/risk_impact/` | `risks.py` (register + UNESCO/IEEE), `governance.py`, `results.py` |
| `audit/ethics_scorecard/` | `criteria.py` (27 checks), `evaluator.py`, `results.py` |
| `dashboard/*.py` | One module per page; `components.py` = theme, cards, charts |
| `tests/test_sentinelai.py` | 24 automated tests |
| `results/` | All generated outputs (recreated by the runner) |
