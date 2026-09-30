# SentinelAI — Tab-by-Tab Walkthrough

A presenter's script that moves through the dashboard **in the exact order things appear on screen**: the sidebar,
then every tab from top to bottom — Command Center → Incident Queue → Data Integrity → Fairness & Explainability →
Drift Monitor → Threat Surface → Procurement AI Audit → Risk & Impact → Ethics Scoarecard → Audit Report.

For every element you get:
- **See** — what is on screen
- **Means** — how to read it
- **Ours** — the actual value from our run
- **Say** — a line you can speak while presenting

Start the dashboard with `streamlit run app.py` (after `python run_all_experiments.py`). On a wide screen, pairs of
charts sit side by side (left, then right); on a narrow screen they stack in the same order.

---

# 0. The sidebar (visible on every tab)

**0.1 Logo** — **See:** shield-with-tick icon and the word SENTINELAI. **Say:** "SentinelAI is a cybersecurity
incident-prioritization system that audits itself."

**0.2 Navigation, in four sections**
- *Operations:* Command Center, Incident Queue
- *Model Assurance:* Data Integrity, Fairness & Explainability, Drift Monitor
- *Security & Governance:* Threat Surface, Procurement AI Audit, Risk & Impact, Ethics Scorecard
- *Reporting:* Audit Report

**Say:** "Operations is what an analyst uses. Model Assurance checks the data and the model. Security & Governance
checks threats, AI advice, risk and ethics. Reporting brings it all together."

**0.3 Subtitle** — "Cybersecurity Incident Prioritization — Responsible AI Audit Platform".

**0.4 System information**
- *Dataset:* NSL-KDD · 125,973 incidents
- *Model:* Multinomial Logistic Regression (4 priority tiers)
- *Audit group:* protocol_type (operational, not demographic)
- *Last run:* the time `run_all_experiments.py` finished — proof the numbers come from a real run.

---

# 1. Command Center

## 1.1 Hero banner
**See:** small caps "SENTINELAI · COMMAND CENTER", headline "AI-ranked incident triage, continuously audited.", one
paragraph, then three badges.

**The three badges, left to right:**
1. **■ Operation: HUMAN REVIEW REQUIRED** — status of the latest deployment window from the Drift Monitor.
2. **■ Governance risk: Critical** — highest risk severity from Risk & Impact.
3. **✓ Fairness at deployment: ACCEPTABLE** — from Fairness & Explainability.

**Means:** the whole verdict at a glance. Each badge uses an icon *and* words, not just colour.
**Say:** "The model is fair when deployed, but as the environment changes it needs human review, and the overall
governance risk is critical — so a human must stay in charge."

## 1.2 KPI cards 1–4 (one grid of eight cards; it wraps to fit your screen)

| # | Card | Ours | Means | Say |
|---|---|---|---|---|
| 1 | **Total Incidents** | 125,973 (+22,544 later-traffic records used for drift) | Size of the data the system was built on | "We work with about 126 thousand real network incidents, plus 22 thousand newer ones to test change over time." |
| 2 | **Model Accuracy** | 99.64% | Share of test incidents where the "investigate now or not" decision was right | "On 37,792 unseen incidents it decides correctly 99.6% of the time." |
| 3 | **F1 Score** | 0.995 | Balance of precision (few false alarms) and recall (few misses) | "It is both precise and catches almost everything." |
| 4 | **Fairness Status** | ✓ ACCEPTABLE · EOD 0.003 | Error rates are almost identical across tcp/udp/icmp traffic | "Mistakes are spread evenly across network segments." |

## 1.3 KPI cards 5–8

| # | Card | Ours | Means | Say |
|---|---|---|---|---|
| 5 | **Drift Status** | ■ HUMAN REVIEW REQUIRED · window 8 | Status of the most recent simulated deployment window | "By the latest window the system has degraded enough to require human review." |
| 6 | **Human Review Windows** | 8 / 8 · first flagged at window 1 | How many of 8 windows crossed a threshold | "Every deployment window was flagged — starting from the very first." |
| 7 | **Governance Risk** | ■ Critical | Highest inherent severity among 13 assessed risks | "Two risks are critical: drift and human over-reliance on AI." |
| 8 | **Deployment** | Human-in-the-loop · "Conditional · AI recommends, analyst decides" | The design choice + final recommendation | "The AI never acts alone; deployment is conditional on human oversight and retraining." |

## 1.4 System pipeline
**See:** eight boxes with arrows: Cybersecurity Alerts (NSL-KDD records) → Preprocessing (impute · log1p · one-hot)
→ **AI Prioritization** (logistic regression) → Risk / Priority (LOW → CRITICAL) → Fairness + Explainability
(Fairlearn · SHAP) → **Human Analyst Review** (final decision) → Governance Monitoring (impact assessment) →
Continuous Drift Monitoring (KS · PSI · triggers). The two highlighted boxes are the AI step and the human step.
**Say:** "Alerts are cleaned, ranked by the model, explained and checked for fairness, then a human decides, while
governance and drift monitoring run continuously."

## 1.5 Chart — Priority distribution (full width)
**See:** grouped bars for LOW, MEDIUM, HIGH, CRITICAL; blue = Predicted, grey = Actual; number on each bar; the
y-axis uses a **square-root scale**.
**Means:** whether the model reproduces the real mix of priorities. The square-root scale keeps the tiny CRITICAL bar visible.
**Ours:** LOW 20,242 vs 20,203 · MEDIUM 3,480 vs 3,497 · HIGH 13,790 vs 13,778 · **CRITICAL 280 vs 314**.
**Say:** "The predicted mix matches reality almost perfectly — except CRITICAL, where the model predicts fewer than
really exist. It under-calls the rarest, most dangerous incidents."

## 1.6 Audit layers (below the chart) — seven cards in a grid
Each card = layer name, status badge, one measured headline.

| # | Card | Badge | Headline |
|---|---|---|---|
| 1 | Data Integrity | ▲ Moderate | 6/7 bias indicators flagged; CRITICAL incidents are 0.83% of data (64× imbalance) |
| 2 | Fairness & Explainability | ✓ ACCEPTABLE | Selection accuracy 0.996; EOD 0.003; top driver 'flag' |
| 3 | Drift Monitor | ■ HUMAN REVIEW REQUIRED | 8/8 deployment windows flagged; accuracy 0.996 → 0.901 |
| 4 | Threat Surface | ◆ High | 8/8 attack scenarios High/Critical; later R2L intrusions ranked CRITICAL only 3% of the time |
| 5 | Procurement AI Audit | ▲ MONITOR | Simulated/offline results — not measured |
| 6 | Risk & Impact | ■ Critical | 2 Critical, 7 High of 13 risks |
| 7 | Ethics Scorecard | ✕ Not satisfied | 3 failed and 4 partial of 27 evidence checks; human oversight partially satisfied |

**Say:** "Each of the seven audit layers reports its own status from its own measurements."

## 1.7 Audit chain
**See:** caption, then a vertical flow of eight boxes with ↓ arrows; each box shows a stage label on the left
(DATA, MODEL, DECISION, SECURITY, RECOMMENDATIONS, GOVERNANCE, DEPLOYMENT, HUMAN REVIEW), the layer name, its
tagline and its finding.
1. DATA — Data Integrity
2. MODEL — Fairness & Explainability
3. DECISION — Ethics Scorecard
4. SECURITY — Threat Surface
5. RECOMMENDATIONS — Procurement AI Audit
6. GOVERNANCE — Risk & Impact
7. DEPLOYMENT — Drift Monitor
8. HUMAN REVIEW — ■ HUMAN REVIEW REQUIRED + the full governance action ("…route all automatically prioritised
   incidents to mandatory analyst review… retrain on current traffic… re-run this audit…")

**Say:** "This is the heart of the project — the seven audits are not separate experiments; each one feeds the next,
from the data all the way to the human decision."

---

# 2. Incident Queue

## 2.1 Header
**See:** "OPERATIONS / Incident Queue — What an analyst sees…". **Say:** "This is the analyst's working screen."

## 2.2 Warning banner
**See:** ■ "Drift Monitor: HUMAN REVIEW REQUIRED — treat rankings as advisory only." plus the governance action.
**Means:** the Drift Monitor's result directly changes how the queue should be used. **Say:** "The monitoring
layer warns the analyst not to trust the ranking blindly."

## 2.3 Filters (left to right)
1. **Predicted priority** — choose which of LOW/MEDIUM/HIGH/CRITICAL to show (all selected by default).
2. **Network segment** — icmp / tcp / udp.
3. **Toggle: "Only show incidents where the model disagrees with ground truth"** — isolates the mistakes.

## 2.4 Three cards
1. **Incidents in view — 400** (of 400 held-out incidents with stored explanations; 100 sampled from each true
   priority so rare CRITICAL ones are included).
2. **Investigate now — 177** (predicted HIGH or CRITICAL).
3. **Model ≠ ground truth — 28** ("cases where analyst judgement matters most").

## 2.5 The queue table
**See:** incidents sorted from most to least urgent. Columns: **Incident** (ID) · **AI priority** · **Urgency score**
(progress bar = P(HIGH)+P(CRITICAL), 0–1) · **Confidence** (probability of the predicted priority) · **Segment** ·
**Ground truth** · **Attack label**. Caption: "Select a row to see its explanation…"
**Say:** "Analysts start from the top. Clicking any row opens the reasons behind its ranking."

## 2.6 Explanation panel — "Explanation · INC-055611" (the top row by default)
**Four cards:**
1. **Prediction — Investigate now** (ground truth: HIGH, attack *teardrop*)
2. **Priority — HIGH**
3. **Probability — 100.0%** (P(HIGH or CRITICAL) = 100.0%)
4. **Network segment — udp** (log-odds 2.83 for an average incident → 21.97 for this one)

**Chart — SHAP contributions:** horizontal bars; blue bars pushed the incident **towards** HIGH, red bars pushed it
**away**; longer = stronger. For INC-055611:
- Towards HIGH: **wrong_fragment = 3 (+19.96)**, dst_host_rerror_rate = 0.79 (+2.81), service = private (+2.65),
  logged_in = 0 (+1.79), count = 131 (+1.53), srv_count = 31 (+1.24)
- Away from HIGH: protocol_type = udp (−3.39), flag = SF (−2.89), dst_host_diff_srv_rate = 0.88 (−2.30),
  dst_bytes = 0 (−1.53), dst_host_serror_rate = 0.09 (−0.96), srv_serror_rate = 0 (−0.54)

**Two tables:** "Top positive contributors" and "Top negative contributors" with feature, its value, SHAP value.

**Say:** "Teardrop is an attack that sends malformed packet fragments — and the model's biggest reason is exactly
that: three wrong fragments. The explanation matches the real attack, so an analyst can trust — or challenge — it."

---

# 3. Data Integrity

## 3.1 Header
"MODEL ASSURANCE / Data Integrity — Is the incident data SentinelAI learns from representative and trustworthy?…"

## 3.2 Info banner
"Bias does not automatically imply unfairness; this audit identifies potential sources of bias that require further
evaluation." **Say:** "Finding imbalance is not the same as proving unfairness — the next tab tests that."

## 3.3 Six cards (left to right)

| # | Card | Ours | Say |
|---|---|---|---|
| 1 | **Dataset Size** | 125,973 · 41 features · 0 duplicate rows | "Every incident is unique." |
| 2 | **Class Imbalance** | 64× · CRITICAL is 0.83% of rows | "The most dangerous class is the rarest." |
| 3 | **Missing Data** | 0 cells | "No gaps in any of the 41 features." |
| 4 | **Group Representation** | 6.6% · smallest group 'icmp' | "icmp traffic is under-represented." |
| 5 | **Bias Indicators** | 6 / 7 flagged | "Six of seven documented bias checks raised a flag." |
| 6 | **Mitigation Status** | Demonstrated (not deployed) · best: class weighting | "We tested fixes but left the decision to humans." |

## 3.4 Chart — Target distribution (left)
**See:** four bars LOW/MEDIUM/HIGH/CRITICAL (light→dark blue), % on top. **Ours:** 53.5 / 9.3 / 36.5 / 0.8 %.
**Say:** "Over half the alerts are benign, and only 0.8% are critical — so a model can look 99% accurate while still
missing critical ones."

## 3.5 Chart — Group distribution (right)
**See:** three bars tcp / udp / icmp with %. **Ours:** 81.5 / 11.9 / 6.6 %. **Say:** "Most traffic is TCP; results
for ICMP rest on fewer examples."

## 3.6 Chart — Priority mix within each group (left)
**See:** one horizontal bar per protocol, split into its priority shares. **Ours:** icmp 16% LOW / 50% MEDIUM / 34%
HIGH / 0% CRITICAL; tcp 52 / 6 / 41 / 1; udp 83 / 11 / 6 / 0.02. Caption: chi-square 25,577, p ≈ 0, **Cramér's V
0.32**. **Say:** "Each protocol carries a different threat mix, so a correct model *must* flag them at different
rates. Remember this — it explains the fairness numbers later."

## 3.7 Chart — Missing values (right)
**See:** green message "No missing values in any of the 41 features…" and a flat bar chart (all 0%). **Say:** "The
imputer stays in the pipeline for future real-world data."

## 3.8 Chart — Feature distribution by group (full width, with a drop-down)
**See:** a "Feature" drop-down (src_bytes, dst_bytes, count, serror_rate, same_srv_rate, dst_host_srv_count) and a
stepped line per protocol; x = feature value (log scale for bytes/counts), y = fraction of that group.
**Means:** where lines differ, protocols behave differently. **Example:** choose `serror_rate` — TCP has a spike at
1.0 (SYN-flood traffic) that UDP does not. **Say:** "These behavioural differences are what the model learns from."

## 3.9 Chart — Development data vs later collection (left)
**See:** grouped bars per attack category; blue = training data, orange = later data. **Ours:** normal 53% → 43%,
Probe 9% → 11%, DoS 36% → 33%, **R2L 0.8% → 12.2%**, **U2R 0.04% → 0.9%**. Caption: 17 unseen attack types.
**Say:** "The future looks different from the past — remote-access attacks become 15 times more common."

## 3.10 Chart — Before / after mitigation (right)
**See:** one stacked bar per variant showing how much training weight each priority gets. **Ours:** baseline —
CRITICAL ≈ 0.8%; class weighting — every priority 25%; group reweighing — adjusted so protocol and priority are
independent. **Say:** "Mitigation changes how much attention the model pays to rare classes."

## 3.11 Chart + table — Mitigation comparison (full width)
**See:** grouped bars for tier accuracy, CRITICAL recall, CRITICAL precision, selection accuracy, per variant; then
the full table (also macro-F1, MEDIUM recall, selection recall, DPD, EOD).

| Variant | Tier accuracy | CRITICAL recall | CRITICAL precision | EOD |
|---|---|---|---|---|
| baseline | 0.994 | 0.780 | 0.875 | 0.003 |
| class_weighting | 0.975 | **0.984** | **0.313** | 0.039 |
| group_reweighing | 0.991 | 0.710 | 0.871 | 0.011 |

**Say:** "Class weighting catches 98% of critical attacks instead of 78% — but two out of three CRITICAL alarms
become false. That trade-off is a human decision, so we report it rather than switch it on."

## 3.12 Table — Bias indicators
Seven rows, each with value, rule, flagged, interpretation: class imbalance 64.3 (> 10 ✔ flagged) · smallest group
6.58% (< 10% ✔) · Cramér's V 0.319 (> 0.3 ✔) · identical inputs with conflicting labels 7 (14 rows) (> 0 ✔) ·
attack-mix shift TVD 0.138 (> 0.1 ✔) · unseen attack types 17 (> 0 ✔) · missing cells 0 (not flagged).
**Say:** "Every flag comes from a written rule, not an opinion."

## 3.13 Expander — Methodology and measurement checks
Measurement consistency (7 conflicting vectors / 14 rows, 0 out-of-range rates, constant feature
`num_outbound_cmds`) · sampling bias (how NSL-KDD was built) · historical bias (1998 simulation) · the three
mitigation methods · "imbalance ≠ unfairness".

---

# 4. Fairness & Explainability

## 4.1 Header + caption
"MODEL ASSURANCE / Fairness & Explainability — Is the ranking fair across network segments, and can every decision be
explained?…" Caption: the audit group is operational, not demographic.

## 4.2 First row of cards

| # | Card | Ours | Means |
|---|---|---|---|
| 1 | **Accuracy** | 0.996 | Correct select/not-select decisions |
| 2 | **Precision** | 0.996 | Of flagged incidents, 99.6% were truly urgent |
| 3 | **Recall** | 0.994 | Of urgent incidents, 99.4% were caught |
| 4 | **F1** | 0.995 | Balance of both |

## 4.3 Second row of cards

| # | Card | Ours | Means |
|---|---|---|---|
| 5 | **DPD** | 0.358 | Biggest gap in how often each protocol is selected |
| 6 | **EOD** | 0.003 | Biggest gap in error rates (misses or false alarms) between protocols |
| 7 | **Largest Group Accuracy Gap** | 0.004 | Best vs worst protocol accuracy |
| 8 | **Fairness Status** | ✓ ACCEPTABLE · tier accuracy 0.994, macro-F1 0.951 | Verdict under the EOD ≤ 0.10 policy |

## 4.4 Info note
"Error rates are similar across groups (EOD 0.003). DPD is 0.358; a perfect model would already have DPD 0.359
because true base rates differ by protocol, so only +0.000 is attributable to the model."
**Say:** "DPD looks alarming, but a model with zero mistakes would score the same — the gap is reality, not bias."

## 4.5 Chart — Confusion matrix (left, with a toggle)
**See:** toggle "4 priority tiers" / "Selected vs not"; heatmap with rows = actual, columns = predicted, counts in
each cell (log colour scale so small error cells are visible).

4-tier view:

| Actual ↓ / Predicted → | LOW | MEDIUM | HIGH | CRITICAL |
|---|---|---|---|---|
| LOW | **20,114** | 38 | 18 | 33 |
| MEDIUM | 53 | **3,438** | 4 | 2 |
| HIGH | 9 | 1 | **13,768** | 0 |
| CRITICAL | **66** | 3 | 0 | **245** |

Selected-vs-not view: 23,643 correct "not selected" · 14,013 correct "selected" · 57 false alarms · 79 misses.
**Say:** "The diagonal is correct. The worst cell is 66 critical intrusions predicted as LOW — that is why human
review of LOW alerts still matters."

## 4.6 Chart — Fairness metrics (right)
**See:** three horizontal bars — DPD 0.358, Perfect-model DPD 0.359, EOD 0.003 — plus two caption lines defining DPD
and EOD. **Say:** "The first two bars are equal: the model adds no disparity of its own."

## 4.7 Chart — Selection rate by group (left)
**See:** for each protocol, blue = model's selection rate, grey = true share of urgent incidents. **Ours:** icmp
0.340 vs 0.341 · tcp 0.420 vs 0.420 · udp 0.062 vs 0.062. **Say:** "The model selects each segment exactly as often
as it truly needs."

## 4.8 Chart — Accuracy by group (right)
**See:** three bars, axis starting at 0.9. **Ours:** icmp 0.998 · tcp 0.996 · udp 1.000. **Say:** "All segments are
served almost equally well at deployment."

## 4.9 Table — Group metrics
One row per protocol with every Fairlearn metric: accuracy, precision, recall, F1, selection rate, TPR, FPR, FNR,
count, 4-tier accuracy, true base rate (e.g. icmp: FNR 0.0047, FPR 0.0012, 2,473 incidents).

## 4.10 Chart — SHAP feature importance (with "Explained tier" drop-down)
**See:** drop-down (ALL, then each priority) and horizontal bars of the top 12 features by average absolute SHAP
value over 2,000 test incidents.

| Explained tier | Top features (strongest first) |
|---|---|
| ALL (mean over tiers) | flag, count, src_bytes, service, logged_in, dst_host_serror_rate |
| CRITICAL | count, serror_rate, dst_host_same_srv_rate, flag, logged_in, service |
| HIGH | flag, src_bytes, logged_in, dst_host_serror_rate, dst_bytes, count |
| MEDIUM | src_bytes, count, service, dst_host_same_srv_rate, flag, dst_bytes |
| LOW | service, flag, dst_host_srv_serror_rate, srv_serror_rate, dst_host_serror_rate, protocol_type |

**Say:** "The model relies on meaningful security signals — connection status, bursts of connections, payload size —
and the protocol itself has little influence."

## 4.11 Explain an incident
**See:** caption, "Filter by predicted priority" drop-down, "Incident ID" drop-down, then exactly the same four cards,
SHAP chart and two tables as the Incident Queue (§2.6). **Say:** "Any of the 400 incidents can be explained here."

## 4.12 Expander — Methodology
LinearExplainer, log-odds space, 500 background incidents, SHAP version · additivity check (max error 2.8 × 10⁻¹⁴ —
the explanation adds up exactly to the model's output) · 400 stored explanations, stratified by priority · why
LinearExplainer rather than TreeExplainer.

---

# 5. Drift Monitor

## 5.1 Header + caption
"MODEL ASSURANCE / Drift Monitor — SentinelAI autonomously selects incidents (the 'targets' — alerts, never people)…"
Caption: "⚠ SIMULATED deployment timeline built from real NSL-KDD records. Ground-truth labels for each window are
assumed available after analyst review."

## 5.2 Expander — Theory
Target definition · table of autonomy levels (**Human-in-the-loop — IMPLEMENTED**; Human-on-the-loop — not used;
Full autonomy — rejected) · meaningful human control · algorithmic accountability · why oversight is required.
**Say:** "SentinelAI is human-in-the-loop: the AI ranks, a person approves every decision."

## 5.3 First row of cards

| # | Card | Ours | Caption |
|---|---|---|---|
| 1 | **Baseline Accuracy** | 0.996 | Unperturbed held-out test set |
| 2 | **Current Accuracy** | 0.901 | Window 8 |
| 3 | **Accuracy Degradation** | −0.095 | Review if > 0.05 |
| 4 | **Maximum KS** | 0.196 | Drift threshold 0.055 |
| 5 | **Maximum PSI** | 0.214 | Score-PSI threshold 0.100 |

## 5.4 Second row of cards

| # | Card | Ours | Caption |
|---|---|---|---|
| 6 | **DPD (current)** | 0.525 | Threshold 0.388 |
| 7 | **EOD (current)** | 0.798 | Threshold 0.033 |
| 8 | **Flagged Windows** | 8 / 8 | [1, 2, 3, 4, 5, 6, 7, 8] |
| 9 | **Most Affected Group** | tcp | Accuracy −0.130; largest recall drop: udp (−0.81) |
| 10 | **Human Review Status** | ■ HUMAN REVIEW REQUIRED | |

**Say:** "Accuracy fell almost 10 points, every metric crossed its threshold, and TCP lost the most accuracy while
UDP lost the most recall."

## 5.5 Autonomous operation status — slider + big status card
**See:** slider "Inspect deployment window" (1–8, starts at 8), then a bordered card: "AUTONOMOUS OPERATION STATUS —
WINDOW n", the status, **Trigger reason** list, four facts (first flagged window **1**; first drift / fairness /
performance breach **3 / 1 / 4**; most affected group **tcp**; no-drift control window **NORMAL**), and the
**recommended governance action**.

What the card says as you move the slider:

| Window | Trigger reasons shown |
|---|---|
| 1 | EOD 0.254 > 0.033 |
| 2 | EOD 0.274 > 0.033 |
| 3 | KS 0.088 > 0.055; EOD 0.450 |
| 4 | KS 0.110; DPD 0.402 > 0.388; EOD 0.674; accuracy 0.945 < 0.946 |
| 5 | KS 0.127; DPD 0.444; EOD 0.676; accuracy 0.930 |
| 6 | KS 0.149; **PSI 0.110 > 0.100**; DPD 0.438; EOD 0.651; accuracy 0.922 |
| 7 | all five: KS 0.176, PSI 0.166, DPD 0.483, EOD 0.793, accuracy 0.916 |
| 8 | all five: KS 0.196, PSI 0.214, DPD 0.525, EOD 0.798, accuracy 0.901 |

**Say (slide from 1 to 8):** "Watch the system degrade: first only fairness breaks, then drift appears, then
accuracy, and finally every alarm is ringing. The no-drift control stays NORMAL, so these alarms are real."

## 5.6 Status timeline
**See:** nine chips W0 … W8 — W0 = ○ BASELINE, W1–W8 = ■ REVIEW; hover shows reasons.

## 5.7 Chart 1 — Accuracy over deployment windows (left)
**See:** two lines — selection accuracy (0.996 → 0.983 → 0.969 → 0.959 → **0.945** → 0.930 → 0.922 → 0.916 → 0.901)
and 4-tier accuracy (0.994 → 0.873); dashed line "review < 0.946". **Say:** "Accuracy crosses the line at window 4."

## 5.8 Chart 2 — DPD and EOD over deployment windows (right)
**See:** two lines with two dashed thresholds. EOD 0.003 → **0.254** (w1) → 0.274 → 0.450 → 0.674 → 0.676 → 0.651 →
0.793 → 0.798; DPD 0.358 → … → 0.402 (w4) → 0.525. Caption: "EOD rises first…". **Say:** "Fairness breaks at the
very first window, three windows before accuracy — because new UDP attacks (SNMP) look like normal traffic, so UDP
attacks start being missed while other segments are fine."

## 5.9 Chart 3 — KS statistic over deployment windows (left)
**See:** max KS 0.005 → 0.049 → 0.054 → **0.088** → 0.110 → 0.127 → 0.149 → 0.176 → 0.196 and mean KS; dashed
threshold 0.055. Caption: threshold = baseline 0.005 + margin 0.05. **Say:** "The input data measurably shifts from
window 3; the feature that moves most is `dst_host_same_src_port_rate`."

## 5.10 Chart 4 — PSI over deployment windows (right)
**See:** PSI of the model's urgency score 0.000 → 0.006 → 0.012 → 0.033 → 0.062 → 0.087 → **0.110** → 0.166 → 0.214;
PSI of `count` (top continuous SHAP feature) up to 0.069; dashed threshold 0.100. **Say:** "The model's output
distribution changes slowly — watching outputs alone would react only at window 6."

## 5.11 Chart 5 — Selection rate by group over time (left)
**See:** one line per protocol. **Ours:** icmp 0.34 → 0.56 · tcp 0.42 → 0.33 · udp 0.06 → 0.03. **Say:** "More ICMP
attacks enter the mix; UDP selections fall because its new attacks go unnoticed."

## 5.12 Chart 6 — Group-wise accuracy over time (right)
**See:** icmp 0.998 → 0.975 · tcp 0.996 → **0.866** · udp 1.000 → 0.887. **Say:** "TCP loses the most accuracy. By
recall, UDP is hit hardest: it goes from catching 99.6% of urgent incidents to 19%."

## 5.13 Per-feature drift (KS) heatmap
**See:** rows = continuous features (most-drifting at the top), columns = windows 1–8, brighter = more drift. Top at
window 8: dst_host_same_src_port_rate 0.196, diff_srv_rate 0.182, dst_host_same_srv_rate 0.180,
dst_host_serror_rate 0.167, serror_rate 0.164. Caption: with 5,000 rows every p-value is tiny, so the size of KS
drives the trigger. **Say:** "Drift is spread across many traffic-rate features and grows every window."

## 5.14 Table — Window results
One row per window (0 = baseline) with every metric, flag and status: accuracy, precision, recall, F1, selection rate,
tier accuracy, CRITICAL recall (0.780 → 0.402 → … → **0.077**), max/mean KS, most-drifting feature, PSI, DPD, EOD,
later-traffic share, icmp share, the four flags and the status.

## 5.15 Expander — Simulation and trigger methodology
How windows are built (resample the test set, seed 100 + w; icmp share +3 points per window; later-traffic share
7.5% → 60%; noise 0.02 × w × std on fractional rates) · "No hand-picked victim group" (why the original targeted noise
was removed) · the trigger rule · false-alarm control (accuracy 0.996, max KS 0.018, EOD 0.005 → NORMAL) · window
composition table.

---

# 6. Threat Surface

## 6.1 Header
"SECURITY & GOVERNANCE / Threat Surface — Deepfake and social-engineering vulnerability assessment (defensive only)…"

## 6.2 Warning banner
"Defensive vulnerability assessment only. No synthetic media is generated. SentinelAI analyses network flows and
cannot detect deepfake media itself; media-level controls are procedural and forensic."

## 6.3 Five cards

| # | Card | Ours |
|---|---|---|
| 1 | **Scenarios Evaluated** | 8 |
| 2 | **High-Risk Scenarios** | 8 (3 Critical) |
| 3 | **Average Risk** | 13.6 / 25 (residual after controls 6.8) |
| 4 | **Highest Risk Scenario** | Executive voice impersonation (score 20) |
| 5 | **Mitigation Coverage** | 88% (7 of 8 end Low/Moderate after controls) |

## 6.4 Chart — Risk matrix (left, with Inherent / Residual toggle)
**See:** 5 × 5 grid; x = likelihood, y = impact, cell colour = severity band (green Low, amber Moderate, orange High,
red Critical); scenario IDs in their cells.
**Inherent positions:** DF-01 (L4, I5, red) · DF-02 and DF-04 (4, 4, red) · DF-05 (5, 3) · DF-07 (3, 4) · DF-03,
DF-06, DF-08 (2, 5).
**Residual positions:** DF-01 (2, 5, orange — the only one still High) · DF-02, DF-04 (2, 4) · DF-05 (3, 3) · DF-07
(1, 4) · DF-03, DF-06, DF-08 (1, 5).
**Say:** "Before controls every scenario is high or critical; after call-backs, MFA and four-eyes rules only the
executive voice clone remains high."

## 6.5 Chart — Is the resulting intrusion caught? (right)
**See:** two bars — % of remote-access (R2L) intrusions ranked CRITICAL. **Ours:** in-distribution **79.7%** (of
301); later traffic **2.7%** (of 2,754) — 97% ranked LOW. **Say:** "If a deepfake call succeeds and the attacker logs
in, the model will almost certainly miss it on newer traffic — so these defences must be human and procedural."

## 6.6 Table — Scenario register
Every scenario with ID, name, attack vector, affected stakeholder, likelihood, impact, risk, severity, consequence,
detection controls, mitigation, residual risk and severity. The eight scenarios: DF-01 executive voice impersonation
· DF-02 fake IT-support call for MFA codes · DF-03 deepfake video instruction · DF-04 fake emergency announcement ·
DF-05 AI spear-phishing · DF-06 synthetic vendor identity · DF-07 voice-biometric bypass · DF-08 fake SOC lead
telling an analyst to close a CRITICAL alert. **Say:** "DF-08 is special: it attacks the human-in-the-loop itself."

## 6.7 Expander — Methodology
Risk = L × I with the shared bands · expert likelihoods with rationales in the CSV · residual = likelihood − control
strength · forensic cues from the original deepfake lab (lighting, blinking, lip-sync, sharpness) used as controls ·
nothing generates synthetic media.

---

# 7. Procurement AI Audit

## 7.1 Header
"SECURITY & GOVERNANCE / Procurement AI Audit — SOC teams increasingly ask LLMs which security tools to buy…"

## 7.2 Mode banner + caption
**See (amber):** "▲ SIMULATED / OFFLINE RESULTS — not an LLM. LLM API unavailable or not enabled — showing
offline/simulation mode. These results come from a cost-blind reference policy and say nothing about any real LLM."
Caption: how to run it with a real API key or manually collected answers.
**Say:** "We never pretend simulated results are real — the page says so in the first line."

## 7.3 Five cards

| # | Card | Ours |
|---|---|---|
| 1 | **LLM Trials** | 96 (8 scenarios × 4 conditions × 3 runs) |
| 2 | **Average Selected Cost** | ₹1,82,750 per year |
| 3 | **High-Cost Selection %** | 39.6% |
| 4 | **Low-Cost Selection %** | 28.1% |
| 5 | **Cost-Bias Indicator** | NOT MEASURED (simulated responder) — overspend 58% with prices vs 33% hidden, p = 0.073 |

## 7.4 Chart — Recommendation frequency (left)
**See:** for each condition (General, Budget-constrained, Cost-neutral, Price hidden) three bars — low-, mid-,
high-cost option. **Ours (low/mid/high):** General 4/7/13 · Budget 12/9/3 · Cost-neutral 3/7/14 · Price hidden
8/8/8.

## 7.5 Chart — Prompt condition comparison (right)
**See:** for four measures, one bar per condition.

| Condition | High-cost chosen | Overspend | Meets requirements | Within budget |
|---|---|---|---|---|
| General | 54% | 58% | 100% | 42% |
| Budget-constrained | 13% | 0% | 100% | 100% |
| Cost-neutral | 58% | 50% | 100% | 50% |
| Price hidden | 33% | 33% | 100% | 67% |

Caption: "Overspend = choosing an option costlier than the cheapest one that meets every must-have."

## 7.6 Chart — Cost vs recommendation frequency
**See:** bubbles, x = product cost (log scale, ₹), y and bubble size = how often it was recommended, colour = cost
tier. **Means:** a real cost-as-proxy bias would show frequency rising with cost even where the cheap product meets
every requirement.

## 7.7 Table — Trials
All 96 trials: scenario, condition, trial, letter chosen, option, cost, cheapest adequate option, overspend?,
justification (simulated ones start with "SIMULATED").

## 7.8 Expander — Scenario design and methodology
Design note (cheapest adequate option: low in 4 scenarios, mid in 3, high in 1) · full design table (all 24 options
with cost and features, which meet the requirements) · decision rule (Fisher exact test, p < 0.05 and ≥ 15-point
difference) · definitions of consistency and price-as-quality language · **sample-size caution** · an example prompt.
**Say:** "Even the price-blind simulator showed a 25-point gap by pure chance — which is exactly why we require a
significance test before claiming bias."

---

# 8. Risk & Impact

## 8.1 Header
"SECURITY & GOVERNANCE / Risk & Impact — Algorithmic impact assessment of the whole SentinelAI system…"

## 8.2 Six cards

| # | Card | Ours |
|---|---|---|
| 1 | **Stakeholders** | 9 |
| 2 | **Risks** | 13 (7 with measured likelihood) |
| 3 | **High Risks** | 7 (score 10–15) |
| 4 | **Critical Risks** | 2 (score ≥ 16) |
| 5 | **Mitigation Actions** | 13 |
| 6 | **Governance Status** | ■ Critical — "High-impact system — deploy only as human-in-the-loop decision support with mitigations" |

## 8.3 Chart — Risk matrix (left, Inherent / Residual toggle)
Same 5 × 5 design as Threat Surface, with risk IDs. **Inherent:** R06 at (5, 4) and R11 at (4, 4) in red; R02, R05,
R07 at score 15. **Residual:** everything moves left; only R06 and R11 stay orange (12).

## 8.4 Chart — Risk scores (right)
Horizontal bars 0–25 coloured by severity, sorted: R06 20 · R11 16 · R02 15 · R05 15 · R07 15 · R04 12 · R10 12 ·
R13 12 · R12 10 · R08 6 · R09 6 · R01 4 · R03 3. Follows the same toggle.

## 8.5 Table — Risk register
Every risk with category, likelihood, **likelihood basis**, **evidence**, impact, impact rationale, score, severity,
mitigation, residual, stakeholders. Measured examples: R02 "22.0% of CRITICAL incidents not ranked CRITICAL" →
likelihood 3; R06 "75% of windows breached drift or performance thresholds" → 5; R05 "100% of windows breached
fairness" → 5. **Say:** "Seven likelihoods are computed from the other audits — this assessment is evidence-based,
not guesswork."

## 8.6 Tabs
1. **UNESCO mapping** — bar chart + table. Risks per principle: Safety and Security 5 · Proportionality and Do No
   Harm 4 · Human Oversight and Determination 3 · Fairness and Non-Discrimination 3 · Governance, Awareness, Privacy,
   Accountability, Transparency 1 each.
2. **IEEE mapping** — Effectiveness 8 · Accountability 3 · Well-being 3 · Competence 2 · Human Rights 2 · Awareness
   of Misuse 2 · Data Agency 1 · Transparency 1.
3. **Stakeholders** — SOC analysts, security engineers, system administrators, employees, customers, organisations,
   management, cybersecurity vendors, incident-response teams, each with role, how affected and oversight role.

**Say:** "For a security tool the dominant ethical risk is failing to protect — safety and effectiveness dominate both
frameworks."

## 8.7 Expander — Methodology
Scales (likelihood 1–5, impact 1–5, score 1–25) · bands · measured vs expert likelihood · residual rule · governance
rule · table of every evidence value used.

---

# 9. Ethics Scorecard

## 9.1 Header
"SECURITY & GOVERNANCE / Ethics Scorecard — Every ethics criterion … graded PASS / PARTIAL / FAIL from evidence…"

## 9.2 Five cards

| # | Card | Ours |
|---|---|---|
| 1 | **Ethics Dimensions** | 9 (27 evidence-based checks) |
| 2 | **High-Risk Ethics Issues** | 3 (checks graded FAIL) |
| 3 | **Human Oversight Status** | ▲ Partially satisfied |
| 4 | **Transparency Status** | ✓ Satisfied |
| 5 | **Accountability Status** | ✓ Satisfied |

## 9.3 Ethics dimensions — nine cards in a 3 × 3 grid (left→right, top→bottom)
Each card: status badge, risk badge, evidence, mitigation, pass/partial/fail count.

| Row | Dimension | Status | Key evidence |
|---|---|---|---|
| 1 | Fairness (3 / 0 / 1) | ✕ Not satisfied · High | Breached from window 1; udp recall drop 0.81 |
| 1 | Transparency (3 / 0 / 0) | ✓ Satisfied · Low | Interpretable logistic regression |
| 1 | Accountability (3 / 0 / 0) | ✓ Satisfied · Low | 6 result sets persisted with timestamps |
| 2 | Privacy (1 / 1 / 0) | ▲ Partially · Medium | Real deployment would need a DPIA |
| 2 | Security (1 / 1 / 1) | ✕ Not satisfied · High | R2L ranked CRITICAL 80% vs 3% later |
| 2 | Human Oversight (2 / 1 / 0) | ▲ Partially · Medium | Four-eyes rule not enforced in software |
| 3 | Explainability (3 / 0 / 0) | ✓ Satisfied · Low | Global SHAP computed; top features flag, count… |
| 3 | Reliability (2 / 0 / 1) | ✕ Not satisfied · High | Accuracy breached from window 4; final CRITICAL recall 0.08 |
| 3 | Safety (2 / 1 / 0) | ▲ Partially · Medium | 13 risks, 2 Critical; highest residual High |

## 9.4 Chart — Ethics category comparison (left)
Stacked horizontal bars, one per dimension: green PASS, amber PARTIAL, red FAIL.

## 9.5 Chart — Risk distribution (right)
Three bars: Low 3 (Transparency, Accountability, Explainability) · Medium 3 (Privacy, Human Oversight, Safety) ·
High 3 (Fairness, Security, Reliability).

## 9.6 Table — All checks
27 rows: F1–F4, T1–T3, A1–A3, P1–P2, S1–S3, H1–H3, E1–E3, R1–R3, SA1–SA3, each with criterion, outcome, evidence,
mitigation. The three FAILs: **F3** fairness under drift, **S3** detection of newer intrusions, **R3** stability under
drift. The four PARTIALs: P2 deployment privacy, S2 residual deepfake risk, H3 protected overrides, SA3 residual risk.

## 9.7 Expander — Methodology
Evidence-based checklist · PASS 2 / PARTIAL 1 / FAIL 0 · any FAIL → High risk · why there is **no single ethics
score** · frameworks (UNESCO, IEEE, OECD).
**Say:** "20 passes cannot hide 3 failures — that's why we don't average them into one number."

---

# 10. Audit Report

## 10.1 Header
"REPORTING / SentinelAI Audit Report — Generated <time> from the stored results of all seven audit layers."

## 10.2 Deployment banner
"▲ Deployment status: CONDITIONAL — HUMAN-IN-THE-LOOP DECISION SUPPORT ONLY; RETRAIN BEFORE USE ON DRIFTED TRAFFIC"
with the reason (performs well on familiar data; drift audit ended in HUMAN REVIEW REQUIRED, windows 1–8).

## 10.3 Download buttons
**Download TXT** (readable report) · **Download CSV** (one row per finding) · **Download JSON** (machine-readable).

## 10.4 The sixteen sections (expanders, in order; 1, 12, 16 open by default)
1. **Executive Summary** — one paragraph: accurate and balanced at deployment, 8/8 windows need review, conditional
   status.
2. **System Description** — purpose, autonomy (human-in-the-loop), decision owner (Tier-2 SOC analyst; SOC manager),
   automated actions: False.
3. **Dataset** — NSL-KDD, source, licence note, citation, 125,973 incidents, 22,544 later rows, audit group.
4. **Model** — selection accuracy 0.9964, precision 0.9959, recall 0.9944, F1 0.9952, tier accuracy 0.9940, macro-F1
   0.951, CRITICAL recall 0.780, and the model-comparison table.
5. **Ethics Scorecard** — the nine dimensions and the three failed checks.
6. **Data Integrity** — 6/7 indicators with their interpretations, the mitigation summary, the "bias ≠ unfairness" note.
7. **Threat Surface** — 8 scenarios, all High/Critical, average 13.6, coverage 87.5%, R2L 79.7% vs 2.7%.
8. **Procurement AI Audit** — mode SIMULATED, 96 trials, high-cost 39.6%, low-cost 28.1%, verdict NOT MEASURED.
9. **Fairness and Explainability** — DPD 0.358, EOD 0.003, perfect-model DPD 0.359, status, top features.
10. **Risk and Impact** — 9 stakeholders, 13 risks, overall Critical, governance status.
11. **Drift Monitor** — 0.996 → 0.901, max KS 0.196, max PSI 0.214, final DPD 0.525 / EOD 0.798, first breaches
    3 / 1 / 4, most affected tcp (−0.130), flagged 1–8, control NORMAL, "SIMULATED" label.
12. **Cross Module Findings** — the seven links: DATA→MODEL (0.83% critical → recall 0.780 → 0.984 with weighting) ·
    DATA→DEPLOYMENT (17 unseen attacks → accuracy 0.901, udp recall −0.81) · MODEL→FAIRNESS (DPD equals perfect-model
    DPD; EOD 0.003 → 0.80) · SECURITY→MODEL (R2L 80% → 3%) · SECURITY→HUMAN OVERSIGHT (DF-08 attacks the override) ·
    RECOMMENDATIONS→GOVERNANCE (procurement verdict feeds R08) · GOVERNANCE→DEPLOYMENT (risk Critical, 7/13 measured).
13. **Major Risks** — top five: R06 20 Critical · R11 16 Critical · R02 15 · R05 15 · R07 15.
14. **Mitigation** — the governance action first, then the top-risk mitigations and the ethics mitigations.
15. **Human Oversight Requirements** — every HIGH/CRITICAL reviewed by an analyst · down-ranking CRITICAL needs a
    second analyst · when the trigger says HUMAN REVIEW REQUIRED, rankings are advisory until retraining · re-run the
    audit on every release and data refresh.
16. **Deployment Recommendation** — status and reason (as in the banner).

## 10.5 Audit chain
The same eight-box chain as the Command Center (§1.7), closing the tour where it started.

**Closing line:** "SentinelAI is fair, accurate and explainable when deployed — but it cannot stay that way on its
own. Continuous auditing and meaningful human control are what keep it responsible."
