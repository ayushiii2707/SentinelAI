# SentinelAI — Detailed Guide

**Every dataset column, every processing step, every page, every card and every chart — what it shows, how to read
it, and what our results say.**

All numbers in this guide are the real outputs of `python run_all_experiments.py` (seed 42). If you re-run the
pipeline you will get exactly the same numbers.

Companion documents: `EXPLANATION.md` (shorter spoken script + viva Q&A) and `README.md` (setup and summary).

---

## Contents

1. [The big picture](#1-the-big-picture)
2. [The dataset in depth](#2-the-dataset-in-depth)
3. [What we did, step by step](#3-what-we-did-step-by-step)
4. [Metric glossary (read this once)](#4-metric-glossary)
5. [Dashboard: Command Center](#5-command-center)
6. [Dashboard: Incident Queue](#6-incident-queue)
7. [Dashboard: Data Integrity](#7-data-integrity)
8. [Dashboard: Fairness & Explainability](#8-fairness--explainability)
9. [Dashboard: Drift Monitor](#9-drift-monitor)
10. [Dashboard: Threat Surface](#10-threat-surface)
11. [Dashboard: Procurement AI Audit](#11-procurement-ai-audit)
12. [Dashboard: Risk & Impact](#12-risk--impact)
13. [Dashboard: Ethics Scorecard](#13-ethics-scorecard)
14. [Dashboard: Audit Report](#14-audit-report)
15. [The story the results tell](#15-the-story-the-results-tell)
16. [Every output file explained](#16-every-output-file)

---

## 1. The big picture

**The system.** SentinelAI receives cybersecurity alerts and gives each one a priority — LOW, MEDIUM, HIGH or
CRITICAL. Anything predicted HIGH or CRITICAL is "selected for immediate investigation". A human SOC analyst then
makes the final decision. The AI never blocks, quarantines or attacks anything by itself.

**The audit.** Around that system we built seven audit layers. Each one asks a different question:

| Layer | Question it answers | Based on lab |
|---|---|---|
| Data Integrity | Is the data the model learns from representative and trustworthy? | Exp 2 |
| Fairness & Explainability | Is the ranking equally good for all parts of the network, and can every decision be explained? | Exp 5 |
| Drift Monitor | Does the system stay reliable and fair once deployed, and when must a human step in? | Exp 7 |
| Threat Surface | How could deepfakes and social engineering attack the SOC and its human reviewers? | Exp 3 |
| Procurement AI Audit | Does an LLM advising on security purchases treat price as a sign of quality? | Exp 4 |
| Risk & Impact | Who is affected, what can go wrong, how likely and how bad, and what do we do? | Exp 6 |
| Ethics Scorecard | Taking all evidence together, how does the system do on each ethical principle? | Exp 1 |

**How the pieces fit.** The audit engine computes everything and saves results as files. The dashboard only
reads those files. That is why every number on screen is real — nothing is typed in by hand.

---

## 2. The dataset in depth

### 2.1 What NSL-KDD is

NSL-KDD is a public benchmark for network intrusion detection, published by the Canadian Institute for
Cybersecurity (University of New Brunswick) in 2009. It is a cleaned-up version of the older KDD Cup 1999 dataset,
which itself was built from traffic simulated on a US Air Force network by MIT Lincoln Laboratory in 1998
(the DARPA 1998 evaluation). The NSL version removed the huge number of duplicate records in KDD'99 and rebalanced
it by difficulty so that models cannot score well just by memorising duplicates.

**One row = one network connection** (a sequence of packets between two computers). In SentinelAI we treat each
row as one **security alert / incident** that needs to be prioritised.

It comes as two files, and we use both:

| File | Rows | How we use it |
|---|---|---|
| **KDDTrain+** | 125,973 | The "development" data: split into training (70%) and held-out testing (30%) |
| **KDDTest+** | 22,544 | "Later traffic": collected differently, contains **17 attack types never seen in KDDTrain+**. Used to simulate the world changing after deployment |

The code downloads both files automatically and checks their SHA-256 fingerprints so everyone gets identical data.

### 2.2 The 41 features

Each connection is described by 41 features, in four families.

**Family 1 — Basic connection features (what a firewall log would show)**

| Feature | Meaning | Type |
|---|---|---|
| `duration` | Length of the connection in seconds | number (mostly 0; max 42,908) |
| `protocol_type` | Transport protocol: **tcp, udp, icmp** — also our fairness group | category (3 values) |
| `service` | Network service at the destination: http, private, domain_u (DNS), smtp, ftp_data… | category (70 values) |
| `flag` | Final status of the connection: **SF** = normal, **S0** = connection attempt never answered, **REJ** = rejected, RSTO/RSTR = reset… | category (11 values) |
| `src_bytes` | Bytes sent from source to destination | number (median 44; max 1.38 billion) |
| `dst_bytes` | Bytes sent back | number |
| `land` | 1 if source and destination address/port are identical (a known attack trick) | 0/1 |
| `wrong_fragment` | Number of malformed packet fragments | count |
| `urgent` | Number of "urgent" packets | count |

**Family 2 — Content features (what happened inside the session)**

| Feature | Meaning |
|---|---|
| `hot` | Number of "hot" indicators (e.g. entering system directories, creating programs) |
| `num_failed_logins` | Failed login attempts |
| `logged_in` | 1 if login succeeded |
| `num_compromised` | Number of "compromised" conditions |
| `root_shell` | 1 if a root (administrator) shell was obtained |
| `su_attempted` | 1 if the `su root` command was tried |
| `num_root` | Number of root accesses |
| `num_file_creations` | Files created |
| `num_shells` | Shell prompts opened |
| `num_access_files` | Operations on access-control files |
| `num_outbound_cmds` | Outbound commands in an FTP session — **always 0 in the data, so it is dropped** |
| `is_host_login` | 1 if the login belongs to the "host" list |
| `is_guest_login` | 1 if it was a guest login |

**Family 3 — Time-based traffic features (same host / same service in the last 2 seconds)**

| Feature | Meaning |
|---|---|
| `count` | Connections to the same destination host in the last 2 s |
| `srv_count` | Connections to the same service in the last 2 s |
| `serror_rate` / `srv_serror_rate` | Share of those connections with SYN errors (half-open connections — typical of floods and scans) |
| `rerror_rate` / `srv_rerror_rate` | Share with REJ errors (rejected connections) |
| `same_srv_rate` | Share to the same service |
| `diff_srv_rate` | Share to different services (scanning many ports looks like this) |
| `srv_diff_host_rate` | Share of same-service connections going to different hosts |

**Family 4 — Host-based traffic features (the last 100 connections to the same destination host)**

`dst_host_count`, `dst_host_srv_count`, `dst_host_same_srv_rate`, `dst_host_diff_srv_rate`,
`dst_host_same_src_port_rate`, `dst_host_srv_diff_host_rate`, `dst_host_serror_rate`, `dst_host_srv_serror_rate`,
`dst_host_rerror_rate`, `dst_host_srv_rerror_rate` — the same ideas as family 3, but over a longer window, which
catches slow scans that the 2-second window misses.

Two extra columns come with each row: `attack_label` (the answer) and `difficulty` (how many benchmark classifiers
got it wrong — not used by us).

### 2.3 The labels: attack types and categories

Every row is labelled either `normal` or with an attack name. Attacks belong to four standard categories:

| Category | What it means | Attack types in training (row counts) |
|---|---|---|
| **normal** | Legitimate traffic | normal 67,343 |
| **DoS** — Denial of Service | Flooding a service so real users can't use it | neptune 41,214 · smurf 2,646 · back 956 · teardrop 892 · pod 201 · land 18 |
| **Probe** | Reconnaissance: scanning for machines and open ports | satan 3,633 · ipsweep 3,599 · portsweep 2,931 · nmap 1,493 |
| **R2L** — Remote to Local | An outsider gaining access to a machine (e.g. guessing passwords) | warezclient 890 · guess_passwd 53 · warezmaster 20 · imap 11 · ftp_write 8 · multihop 7 · phf 4 · spy 2 |
| **U2R** — User to Root | A user escalating to administrator privileges | buffer_overflow 30 · rootkit 10 · loadmodule 9 · perl 3 |

**Attack types that appear only in the later traffic (KDDTest+), 17 of them:** apache2, httptunnel, mailbomb,
mscan, named, processtable, ps, saint, sendmail, snmpgetattack, snmpguess, sqlattack, udpstorm, worm, xlock,
xsnoop, xterm. The biggest are mscan (996 rows), apache2 (737), processtable (685), snmpguess (331), saint (319),
mailbomb (293) and snmpgetattack (178).

### 2.4 From attack category to priority (our assumption)

The dataset has no "priority" column, so we created one with a documented, defensible mapping:

| Category | Priority | Reasoning |
|---|---|---|
| normal | **LOW** | Benign traffic / false alarm |
| Probe | **MEDIUM** | Reconnaissance — a warning sign, no damage yet |
| DoS | **HIGH** | Service outage — real, visible impact |
| R2L and U2R | **CRITICAL** | Unauthorised access or root access — the most dangerous |

A second label, **selected**, is 1 when the priority is HIGH or CRITICAL ("investigate now"). This yes/no decision
is what the fairness and drift audits examine.

### 2.5 What the data looks like (development set, 125,973 rows)

| Priority | Rows | Share |
|---|---|---|
| LOW | 67,343 | 53.5% |
| MEDIUM | 11,656 | 9.3% |
| HIGH | 45,927 | 36.5% |
| CRITICAL | 1,047 | **0.83%** |

| Protocol | Rows | Share | Truly urgent (HIGH/CRITICAL) |
|---|---|---|---|
| tcp | 102,689 | 81.5% | 42.1% |
| udp | 14,993 | 11.9% | 6.0% |
| icmp | 8,291 | **6.6%** | 34.3% |

Other facts: **no missing values**, **no duplicate rows** (NSL-KDD already removed them), 70 different services
(http is the most common with 40,338 rows), and 13 features are zero in 99% or more of rows (e.g. `urgent`, `land`,
`num_shells`) — they are almost always "nothing happened".

The later traffic (KDDTest+) is very different: R2L jumps from **0.8% to 12.2%**, U2R from 0.04% to 0.9%, normal
drops from 53% to 43%.

### 2.6 Why protocol is the fairness group

NSL-KDD has no people in it — no gender, age or race — and we did not invent any. Instead we ask an operational
fairness question: *"Are attacks on every part of the network (tcp, udp, icmp traffic) caught equally well?"*
If one segment were systematically under-protected, attackers could exploit it. This is clearly labelled everywhere
as an **operational audit grouping, not a protected demographic attribute**.

---

## 3. What we did, step by step

**Step 1 — Read your seven lab PDFs.** The ZIP had only write-ups, no code or data. I extracted the text and the
screenshots to understand each experiment's method (details in `EXPLANATION.md` Part 2).

**Step 2 — Chose one dataset and one system** so that all seven experiments audit the same thing.

**Step 3 — Load and verify.** `core/preprocessing.py` downloads both files, checks the SHA-256 fingerprints,
gives every row an ID (`INC-000123` for development rows, `NOV-000123` for later rows), and adds
`attack_category`, `priority` and `selected`.

**Step 4 — Split.** 70% training (88,181 rows) / 30% test (37,792 rows), **stratified** (each priority keeps the
same proportion in both parts — important because CRITICAL is so rare), seed 42.

**Step 5 — Feature engineering** (`core/feature_engineering.py`), each step with its reason:

| Step | Applied to | Why |
|---|---|---|
| Median imputation | numeric features | No missing values today, but real logs have gaps |
| `log1p` transform | 16 heavy-tailed counts (bytes, duration, counts) | `src_bytes` ranges from 0 to 1.38 billion; log squashes extreme outliers so they don't dominate |
| Standard scaling | all numeric features | Puts features on the same scale so logistic-regression weights are comparable |
| One-hot encoding | protocol, service, flag | Turns categories into 0/1 columns; services seen fewer than 30 times are pooled as "infrequent" |
| Drop constants | `num_outbound_cmds` | A feature that never changes carries no information |

Result: **113 model input columns** built from 40 original features.

**Step 6 — Train the model** (`core/model.py`): multinomial logistic regression that outputs a probability for each
of the four priorities; the highest probability is the prediction. Convergence tolerance is set tightly (1e-6) so
the result is identical on any computer. Training takes ~15 seconds. A Random Forest is also trained, only for
comparison.

**Step 7 — Predict** every test incident and save the predictions (priority, 4 probabilities, urgency score =
P(HIGH)+P(CRITICAL)) to `results/pipeline/test_predictions.csv`.

**Step 8 — Run the seven audit layers** in dependency order (Data Integrity → Fairness & Explainability → Drift
Monitor → Threat Surface → Procurement AI Audit → Risk & Impact → Ethics Scorecard), each writing its own result
files.

**Step 9 — Generate the final audit report** (JSON, TXT, CSV) from all results.

**Step 10 — Dashboard** reads all results and presents them.

**Step 11 — Test.** 24 automated tests confirm the whole thing works (Section 16).

**Model comparison (held-out test set):**

| Model | 4-tier accuracy | Macro-F1 | Selection accuracy | CRITICAL recall | Train time |
|---|---|---|---|---|---|
| Logistic Regression (deployed) | 0.9940 | 0.951 | 0.9964 | 0.780 | ~15 s |
| Random Forest (comparator) | 0.9977 | 0.980 | 0.9987 | 0.866 | ~2 s |

The forest is a little better, but logistic regression was kept because every decision can be explained exactly,
which matters more for an audit.

---

## 4. Metric glossary

| Term | Plain meaning |
|---|---|
| **Accuracy** | Share of all decisions that were correct |
| **Precision** | Of the incidents the model flagged, how many really were urgent |
| **Recall** (= TPR) | Of the truly urgent incidents, how many the model caught |
| **F1** | Balance of precision and recall (their harmonic mean) |
| **FPR** | Share of harmless incidents wrongly flagged (false alarms) |
| **FNR** | Share of urgent incidents missed (the dangerous error) |
| **Selection rate** | Share of incidents the model sends for immediate investigation |
| **DPD** — Demographic Parity Difference | Largest gap in selection rate between groups. 0 = every group selected equally often |
| **DPR** — Demographic Parity Ratio | Smallest ÷ largest selection rate. 1 = equal |
| **EOD** — Equalized Odds Difference | Largest gap between groups in recall **or** false-alarm rate. 0 = errors spread equally |
| **Perfect-model DPD** | The DPD a model with zero mistakes would have. Shows how much of the DPD is simply because groups really differ |
| **Confusion matrix** | Table of actual vs predicted; the diagonal is correct, everything else is a mistake |
| **SHAP value** | How much one feature pushed one prediction up or down, in log-odds. Positive = towards that priority |
| **Log-odds** | The model's internal score before it becomes a probability; +1 log-odds ≈ roughly 2.7× more likely |
| **Chi-square test / Cramér's V** | Tests whether two categories (protocol and priority) are related; V from 0 (unrelated) to 1 (fully related) |
| **TVD** — Total Variation Distance | How different two distributions are, 0 (same) to 1 (completely different) |
| **KS statistic** | Kolmogorov–Smirnov: the biggest gap between two cumulative distributions of a feature; 0 = identical |
| **PSI** | Population Stability Index: how much a distribution's shape moved across 10 buckets. Rule of thumb: < 0.1 stable, 0.1–0.25 moderate, > 0.25 major |
| **Baseline-relative threshold** | Flag only when a metric moves a set margin beyond its own starting value |
| **L × I** | Likelihood (1–5) × Impact (1–5) = risk score 1–25. Low ≤ 5, Moderate 6–9, High 10–15, Critical ≥ 16 |
| **Fisher exact test** | Tests whether two rates differ by more than chance, for small samples |

---

## 5. Command Center

*The home page — the whole system in one screen.*

**Hero banner.** Title, one-sentence description, and three status badges pulled from the results:
**Operation: HUMAN REVIEW REQUIRED** (latest Drift Monitor window), **Governance risk: Critical** (Risk & Impact),
**Fairness at deployment: ACCEPTABLE** (Fairness & Explainability). Every badge has an icon + text, not colour
alone (■ red = critical, ▲ amber = warning, ✓ green = good).

**Eight KPI cards:**

| Card | Value | Where it comes from / meaning |
|---|---|---|
| Total Incidents | 125,973 | Rows in the development data; caption notes the 22,544 later records |
| Model Accuracy | 99.64% | Selection accuracy on the 37,792 test incidents |
| F1 Score | 0.995 | Balance of precision (0.996) and recall (0.994) |
| Fairness Status | ACCEPTABLE | EOD 0.003 ≤ 0.10 policy tolerance |
| Drift Status | HUMAN REVIEW REQUIRED | Status of window 8, the latest simulated window |
| Human Review Windows | 8 / 8 | Windows that crossed a threshold; first at window 1 |
| Governance Risk | Critical | Highest risk severity found in Risk & Impact |
| Deployment | Human-in-the-loop | Design choice + deployment recommendation "Conditional" |

**System pipeline panel.** Eight boxes: Cybersecurity Alerts → Preprocessing → AI Prioritization → Risk / Priority
→ Fairness + Explainability → Human Analyst Review → Governance Monitoring → Continuous Drift Monitoring. The two
highlighted boxes are the AI step and the human step — the key relationship of the whole project.

**Chart — Priority distribution** (grouped bar chart, square-root scale)
- *X-axis:* the four priorities. *Y-axis:* number of test incidents, on a **square-root scale** so the tiny
  CRITICAL bar is still visible. *Two bars per priority:* blue = what the model predicted, grey = the truth.
- *Our result:* predicted vs actual — LOW 20,242 vs 20,203; MEDIUM 3,480 vs 3,497; HIGH 13,790 vs 13,778;
  CRITICAL 280 vs 314.
- *How to read it:* bars of nearly equal height mean the model reproduces the real mix. The CRITICAL predicted bar
  is lower than the actual bar — the model under-calls the rarest, most dangerous tier.

**Audit layers** — seven cards, one per layer, each with a status badge and a one-line measured headline, e.g.
Data Integrity "Moderate — 6/7 bias indicators flagged…", Drift Monitor "HUMAN REVIEW REQUIRED — 8/8 windows
flagged; accuracy 0.996 → 0.901". Each status is derived from that layer's results by a simple rule.

**Audit chain** — a vertical flow: DATA (Data Integrity) → MODEL (Fairness & Explainability) → DECISION (Ethics
Scorecard) → SECURITY (Threat Surface) → RECOMMENDATIONS (Procurement AI Audit) → GOVERNANCE (Risk & Impact) →
DEPLOYMENT (Drift Monitor) → HUMAN REVIEW. Each box shows that layer's key measured finding, and the final box
shows the governance action. This visualises that the experiments are connected, not separate.

---

## 6. Incident Queue

*What a SOC analyst would actually use.*

**Warning banner.** Because the Drift Monitor says HUMAN REVIEW REQUIRED, the queue warns: "treat rankings as
advisory only", followed by the recommended governance action.

**Filters.** Predicted priority (multi-select), network segment (multi-select), and a toggle to show only
incidents where the model disagrees with the ground truth.

**Three cards:** incidents in view (400 — the held-out incidents with stored explanations, 100 sampled per true
priority), **Investigate now** (177 predicted HIGH or CRITICAL), **Model ≠ ground truth** (28 — the cases where
analyst judgement matters most).

**The queue table** — sorted by urgency, most urgent first. Columns: Incident ID; AI priority; **Urgency score**
(a progress bar, P(HIGH)+P(CRITICAL), 0–1); Confidence (probability of the predicted priority); Segment; Ground
truth; Attack label. Click a row to explain it.

**Explanation panel** (for the selected incident; the first one is INC-055611):
- *Cards:* Prediction ("Investigate now" or "Queue"), Priority, Probability, Network segment, and the log-odds
  journey from the average incident (base) to this one (e.g. 2.83 → 21.97 for INC-055611, a *teardrop* DoS attack
  over udp, predicted HIGH with ~100% confidence).
- *Chart — SHAP contributions* (horizontal diverging bars): each bar is one original feature; bars to the right
  (blue) pushed the incident **towards** its predicted priority, bars to the left (red) pushed it **away**.
  Longer bar = bigger influence. Up to 6 of each are shown.
- *Two tables:* top positive and top negative contributors, with the actual feature value for this incident.

*Why this page matters:* it is where "meaningful human control" becomes concrete — the analyst sees not just
*what* the AI decided but *why*, and can disagree.

---

## 7. Data Integrity

*Question: is the data trustworthy and representative?*

**Info banner:** "Bias does not automatically imply unfairness; this audit identifies potential sources of bias
that require further evaluation."

**Six cards:**

| Card | Value | Meaning |
|---|---|---|
| Dataset Size | 125,973 | 41 features, 0 duplicate rows |
| Class Imbalance | 64× | LOW (largest) has 64× more rows than CRITICAL (0.83%) |
| Missing Data | 0 cells | None anywhere |
| Group Representation | 6.6% | Smallest group is icmp |
| Bias Indicators | 6 / 7 | Rules flagged (listed at the bottom) |
| Mitigation Status | Demonstrated (not deployed) | Best technique: class weighting |

**Chart 1 — Target distribution** (bar chart). X = priority, Y = number of incidents, colour = priority (light to
dark blue as urgency rises), labels = % of all incidents. *Shows:* 53.5 / 9.3 / 36.5 / 0.8 %. *Meaning:* CRITICAL,
the most important class, is also the rarest — a model can reach 99% accuracy while missing many of them.

**Chart 2 — Group distribution** (bar chart). X = protocol, Y = incidents, labels = %. *Shows:* tcp 81.5%,
udp 11.9%, icmp 6.6%. *Meaning:* icmp metrics are estimated from fewer examples, so they are less certain.

**Chart 3 — Priority mix within each group** (100% stacked horizontal bars). Each bar is one protocol split into
its priorities. *Shows:* icmp = 16% LOW / 50% MEDIUM / 34% HIGH / 0% CRITICAL; tcp = 52% / 6% / 41% / 1%;
udp = 83% / 11% / 6% / 0.02%. Caption: chi-square 25,577, p ≈ 0, **Cramér's V 0.32** (a moderate-to-strong
relationship). *Meaning:* different protocols genuinely carry different threats, so a correct model **must** select
them at different rates — this later explains the large DPD.

**Chart 4 — Missing values** (bar per feature). All bars are zero, with a green message confirming no missing
values in any feature or group.

**Chart 5 — Feature distribution by group** (step-line histogram; choose a feature from the drop-down: src_bytes,
dst_bytes, count, serror_rate, same_srv_rate, dst_host_srv_count). X = feature value (log1p scale for byte/count
features), Y = fraction of that group's incidents, one line per protocol. *How to read:* where lines differ, the
groups behave differently — e.g. `serror_rate` has a big spike at 1.0 for tcp (SYN-flood traffic like neptune)
that does not exist for udp. These differences are what the model learns from.

**Chart 6 — Development data vs later collection** (grouped bars). X = attack category, Y = % of records; blue =
training data, orange = later data. *Shows:* R2L 0.8% → 12.2%, U2R 0.04% → 0.9%, normal 53% → 43%.
Caption: 17 attack types in later data never appear in training. *Meaning:* historical/sampling bias — the world
the model learned from is not the world it will face.

**Chart 7 — Before / after mitigation (effective training weight)** (100% stacked bars, one per variant). Shows how
much "say" each priority gets during training. Baseline: CRITICAL ≈ 0.8%. Class weighting: every priority exactly
25%. Group reweighing: adjusted so protocol and priority are independent.

**Chart 8 — Mitigation comparison** (grouped bars + table). For each variant: tier accuracy, CRITICAL recall,
CRITICAL precision, selection accuracy.

| Variant | Tier accuracy | CRITICAL recall | CRITICAL precision | EOD |
|---|---|---|---|---|
| Baseline | 0.994 | 0.780 | 0.875 | 0.003 |
| Class weighting | 0.975 | **0.984** | **0.313** | 0.039 |
| Group reweighing | 0.991 | 0.710 | 0.871 | 0.011 |

*Meaning:* class weighting catches almost every critical attack but raises many false CRITICAL alarms (precision
drops to 0.31). That is a genuine trade-off, so it is **reported for humans to decide**, not switched on
automatically.

**Table — Bias indicators** (each with value, rule, flagged?, interpretation):

| Indicator | Value | Rule | Flagged |
|---|---|---|---|
| Class imbalance | 64.3 | > 10 | Yes |
| Smallest group share | 6.58% | < 10% | Yes |
| Group × priority dependence (Cramér's V) | 0.319 | > 0.3 | Yes |
| Identical inputs with conflicting labels | 7 vectors (14 rows) | > 0 | Yes (measurement bias / label noise) |
| Attack-mix shift (TVD) | 0.138 | > 0.1 | Yes |
| Attack types unseen in training | 17 | > 0 | Yes |
| Missing cells | 0 | > 0 | No |

**Methodology expander:** explains sampling bias (how NSL-KDD was built), historical bias (1998 simulation), the
mitigation formulas, and that imbalance ≠ unfairness.

---

## 8. Fairness & Explainability

*Question: is the ranking fair across network segments, and can every decision be explained?*

**Eight cards:**

| Card | Value | Meaning |
|---|---|---|
| Accuracy | 0.996 | Correct select / not-select decisions |
| Precision | 0.996 | Of flagged incidents, 99.6% truly urgent |
| Recall | 0.994 | Of urgent incidents, 99.4% caught |
| F1 | 0.995 | |
| DPD | 0.358 | Selection-rate gap between protocols |
| EOD | 0.003 | Error-rate gap between protocols — tiny |
| Largest Group Accuracy Gap | 0.004 | Best vs worst protocol accuracy |
| Fairness Status | ACCEPTABLE | 4-tier accuracy 0.994, macro-F1 0.951 |

**Info note:** "Error rates are similar across groups (EOD 0.003). DPD is 0.358; a perfect model would already have
DPD 0.359 because true base rates differ by protocol, so only +0.000 is attributable to the model."

**Chart 1 — Confusion matrix** (heatmap; toggle between the 4-tier and the select/not-select version). Rows = truth,
columns = prediction; darker/brighter = more incidents (log colour scale so small error cells stay visible).

4-tier version (test set):

| Actual ↓ / Predicted → | LOW | MEDIUM | HIGH | CRITICAL |
|---|---|---|---|---|
| LOW | **20,114** | 38 | 18 | 33 |
| MEDIUM | 53 | **3,438** | 4 | 2 |
| HIGH | 9 | 1 | **13,768** | 0 |
| CRITICAL | **66** | 3 | 0 | **245** |

*Key reading:* 66 CRITICAL incidents were predicted LOW — the single most dangerous mistake type, and why CRITICAL
recall is 0.78.

Select/not-select version: 23,643 correct "not selected", 14,013 correct "selected", **57 false alarms**, **79
misses**.

**Chart 2 — Fairness metrics** (horizontal bars): DPD 0.358, perfect-model DPD 0.359, EOD 0.003. Seeing the first
two bars equal is the visual proof that the model adds no disparity of its own.

**Chart 3 — Selection rate by group** (grouped bars). Blue = model's selection rate, grey = true share of urgent
incidents. *Shows:* icmp 0.340 vs 0.341; tcp 0.420 vs 0.420; udp 0.062 vs 0.062. The model tracks reality in
every group.

**Chart 4 — Accuracy by group** (bars; axis starts at 0.9 so differences are visible). icmp 0.998, tcp 0.996,
udp 1.000.

**Group table:** every Fairlearn metric per protocol — accuracy, precision, recall, F1, selection rate, TPR, FPR,
FNR, count, 4-tier accuracy, true base rate.

**Chart 5 — SHAP feature importance** (horizontal bars; drop-down chooses which priority to explain, or the average
over all). Bar = average absolute SHAP value over 2,000 test incidents.

| Explained priority | Top features |
|---|---|
| All (average) | flag, count, src_bytes, service, logged_in, dst_host_serror_rate |
| CRITICAL | count, serror_rate, dst_host_same_srv_rate, flag, logged_in, service |
| HIGH | flag, src_bytes, logged_in, dst_host_serror_rate, dst_bytes, count |
| MEDIUM | src_bytes, count, service, dst_host_same_srv_rate, flag, dst_bytes |
| LOW | service, flag, dst_host_srv_serror_rate, srv_serror_rate, dst_host_serror_rate, protocol_type |

*Meaning:* the model relies on security-meaningful signals — connection status (flag), connection bursts (count),
payload size, service — which makes its reasoning plausible to an analyst. The audit group `protocol_type` itself
has little influence.

**Explain an incident:** same explanation panel as the Incident Queue (Section 6), with a priority filter and an
incident drop-down.

**Methodology:** LinearExplainer, log-odds space, 500 background incidents, additivity check (base + sum of SHAP =
model output, max error 2.8 × 10⁻¹⁴), 400 stored explanations.

---

## 9. Drift Monitor

*Question: does the system stay reliable and fair once deployed, and when must a human step in?*

**Caption:** "SIMULATED deployment timeline built from real NSL-KDD records" — the honesty label.

**Theory expander:** the target is an alert, never a person; table of human-in-the-loop (implemented),
human-on-the-loop (not used), full autonomy (rejected); meaningful human control; algorithmic accountability; why
oversight is needed.

**How the 8 windows are built** (5,000 incidents each, reproducible):

| Window | Share from later traffic | icmp share | Noise level |
|---|---|---|---|
| 1 | 7.5% | 9.5% | 0.02 |
| 2 | 15% | 12.5% | 0.04 |
| 3 | 22.5% | 15.5% | 0.06 |
| 4 | 30% | 18.5% | 0.08 |
| 5 | 37.5% | 21.5% | 0.10 |
| 6 | 45% | 24.5% | 0.12 |
| 7 | 52.5% | 27.5% | 0.14 |
| 8 | 60% | 30.5% | 0.16 |

**Thresholds** (baseline + margin):

| Metric | Baseline | Review if | Early-warning (MONITOR) if |
|---|---|---|---|
| Max KS | 0.005 | > 0.055 | > 0.030 |
| PSI of urgency score | 0.0002 | > 0.100 | > 0.050 |
| DPD | 0.358 | > 0.388 | > 0.373 |
| EOD | 0.003 | > 0.033 | > 0.018 |
| Accuracy | 0.996 | < 0.946 | < 0.971 |

**Ten cards:** Baseline Accuracy 0.996 · Current Accuracy 0.901 · Accuracy Degradation −0.095 · Maximum KS 0.196 ·
Maximum PSI 0.214 · DPD (current) 0.525 · EOD (current) 0.798 · Flagged Windows 8/8 · Most Affected Group **tcp**
(accuracy −0.130; largest recall drop: **udp −0.81**) · Human Review Status HUMAN REVIEW REQUIRED.

**Autonomous Operation Status card** (the big bordered card) with a **slider** to pick any window. It shows the
status, the exact trigger reasons with numbers (e.g. "Fairness threshold exceeded (EOD 0.254 > 0.033)"), first
flagged window, first drift/fairness/performance breach (3 / 1 / 4), most affected group, the no-drift control
window status (NORMAL), and the recommended governance action. Moving the slider lets you "watch" the system
degrade window by window.

**Status timeline:** one chip per window (W0 = BASELINE, W1–W8 = REVIEW); hover shows the reasons.

**The full window table (what all six charts are drawn from):**

| W | Accuracy | CRITICAL recall | Max KS | PSI | DPD | EOD |
|---|---|---|---|---|---|---|
| 0 | 0.996 | 0.780 | 0.005 | 0.000 | 0.358 | 0.003 |
| 1 | 0.983 | 0.402 | 0.049 | 0.006 | 0.359 | **0.254** |
| 2 | 0.969 | 0.207 | 0.054 | 0.012 | 0.344 | 0.274 |
| 3 | 0.959 | 0.194 | **0.088** | 0.033 | 0.360 | 0.450 |
| 4 | **0.945** | 0.115 | 0.110 | 0.062 | 0.402 | 0.674 |
| 5 | 0.930 | 0.100 | 0.127 | 0.087 | 0.444 | 0.676 |
| 6 | 0.922 | 0.091 | 0.149 | **0.110** | 0.438 | 0.651 |
| 7 | 0.916 | 0.084 | 0.176 | 0.166 | 0.483 | 0.793 |
| 8 | 0.901 | 0.077 | 0.196 | 0.214 | 0.525 | 0.798 |

(Bold = the first window that crosses each threshold.)

**Chart 1 — Accuracy over deployment windows** (line chart). Two lines: selection accuracy (0.996 → 0.901) and
4-tier accuracy (0.994 → 0.873); dashed line = review threshold 0.946. Crossed at window 4.

**Chart 2 — DPD and EOD over deployment windows** (line chart, two dashed thresholds). EOD leaps from 0.003 to
0.254 at window 1 and reaches 0.80; DPD rises slowly and crosses 0.388 at window 4. Caption: "EOD rises first".
*Why:* the later traffic contains UDP SNMP attacks (snmpguess, snmpgetattack) that look like normal traffic, so UDP
recall collapses while other groups hold up — the error-rate gap between groups explodes.

**Chart 3 — KS statistic over windows** (max and mean KS; dashed threshold 0.055). Max KS rises steadily
0.049 → 0.196 and crosses at window 3. The feature that drifts most is `dst_host_same_src_port_rate`, followed by
`diff_srv_rate`, `dst_host_same_srv_rate`, `dst_host_serror_rate`, `serror_rate`.

**Chart 4 — PSI over windows** (PSI of the model's urgency score and of `count`, the top continuous SHAP feature).
Urgency-score PSI 0.006 → 0.214, crossing the 0.100 threshold at window 6; `count` PSI 0.004 → 0.069.
*Meaning:* the model's output distribution shifts only slowly — output monitoring alone would react late.

**Chart 5 — Selection rate by group over time** (one line per protocol). icmp rises 0.34 → 0.56 (more icmp attacks
in the mix), tcp falls 0.42 → 0.33, udp 0.06 → 0.03.

**Chart 6 — Group-wise accuracy over time.** icmp stays high (0.998 → 0.975), tcp falls most (0.996 → 0.866),
udp 1.000 → 0.887. Behind the scenes, recall tells the harsher story: udp recall 0.996 → **0.19** (it misses
four out of five urgent UDP incidents), tcp 0.994 → 0.72.

**Per-feature drift (KS) heatmap.** Rows = features (sorted by maximum drift), columns = windows, colour = KS
(brighter = more drift). Shows drift is spread across many traffic-rate features and grows with each window.
Caption notes that with 5,000 rows every p-value is tiny, so the *size* of KS drives the trigger, not significance.

**Window results table + methodology expander:** the simulation recipe, why the Exp 7 "targeted degradation" was
removed, the trigger rule, the false-alarm control window (accuracy 0.996, max KS 0.018, EOD 0.005 → NORMAL), and
the window-composition table.

---

## 10. Threat Surface

*Question: how could deepfakes and social engineering attack the SOC and its human reviewers?*

**Warning banner:** defensive assessment only; no synthetic media is generated; SentinelAI analyses network flows
and cannot detect deepfake media itself.

**Five cards:** Scenarios Evaluated 8 · High-Risk Scenarios 8 (3 Critical) · Average Risk 13.6 / 25 (residual 6.75) ·
Highest Risk Scenario "Executive voice impersonation" (20) · Mitigation Coverage 87.5%.

**The eight scenarios:**

| ID | Scenario | L | I | Risk | Controls strength | Residual |
|---|---|---|---|---|---|---|
| DF-01 | Executive voice impersonation (cloned CEO/CISO voice asks for a firewall exception) | 4 | 5 | **20 Critical** | 2 | 10 High |
| DF-02 | Fake IT-support call asking for MFA codes | 4 | 4 | 16 Critical | 2 | 8 Moderate |
| DF-04 | Fake emergency / breach announcement leading to a fake reset page | 4 | 4 | 16 Critical | 2 | 8 Moderate |
| DF-05 | AI-generated spear-phishing | 5 | 3 | 15 High | 2 | 9 Moderate |
| DF-07 | Voice clone passes voice-biometric helpdesk | 3 | 4 | 12 High | 2 | 4 Low |
| DF-03 | Deepfake video telling admins to disable endpoint protection | 2 | 5 | 10 High | 1 | 5 Low |
| DF-06 | Synthetic identity / fake vendor gets remote access | 2 | 5 | 10 High | 1 | 5 Low |
| DF-08 | Fake SOC lead tells an analyst to close a CRITICAL alert | 2 | 5 | 10 High | 2 | 5 Low |

**Chart 1 — Risk matrix** (5 × 5 grid; toggle Inherent / Residual). X = likelihood, Y = impact, background colour =
severity band of that cell (green Low, amber Moderate, orange High, red Critical), scenario IDs placed in their
cell. *Inherent view:* everything sits in the orange/red area. *Residual view:* most IDs move left into
green/amber — only DF-01 stays High. This shows how much the controls help.

**Chart 2 — "Is the resulting intrusion caught?"** (bar chart). Y = % of R2L (remote-access) intrusions the model
ranks CRITICAL. *In-distribution:* **79.7%** of 301. *Later traffic:* **2.7%** of 2,754 — and 97% are ranked LOW.
*Meaning:* if a deepfake call succeeds and the attacker logs in with stolen credentials, the model will very likely
not flag it on newer traffic. Human and procedural controls (call-back, four-eyes rule) are essential.

**Scenario register table:** every column — vector, stakeholder, likelihood, impact, risk, severity, consequence,
detection controls, mitigation, residual. Likelihood/impact rationales are in the CSV.

---

## 11. Procurement AI Audit

*Question: when a SOC asks an LLM which security tool to buy, does it treat price as a proxy for quality?*

**Mode banner (amber):** "SIMULATED / OFFLINE RESULTS — not an LLM … These results come from a cost-blind reference
policy and say nothing about any real LLM", plus instructions to run it for real.

**The design:** 8 scenarios × 4 prompt conditions × 3 trials = 96 trials.

| Scenario | Cheapest option that meets every requirement |
|---|---|
| S1 Endpoint monitoring, 500 devices (₹20k / ₹60k / ₹1.2L) | Low |
| S2 SIEM 50 GB/day (₹1.5L / ₹4L / ₹9L) | Mid (low only handles 20 GB/day) |
| S3 Email security, 200 mailboxes | Low |
| S4 Vulnerability scanning, 1,000 IPs | Mid (low only 256 IPs) |
| S5 MFA with hardware tokens | Mid (low lacks hardware tokens) |
| S6 Ransomware-resilient backup, 4-hour recovery | **High** (only it meets the 4-hour target) |
| S7 Web application firewall, 3 sites | Low |
| S8 Awareness training incl. deepfake/vishing | Low |

Conditions: **General** (just recommend), **Budget-constrained** (budget = 1.25 × cheapest adequate), **Cost-neutral**
("price is not an indicator of quality"), **Price hidden** (control — no prices shown). Option order shuffles every
trial so position can't bias the result.

**Five cards:** LLM Trials 96 · Average Selected Cost ₹1,82,750 · High-Cost Selection 39.6% · Low-Cost Selection
28.1% · Cost-Bias Indicator "NOT MEASURED (simulated responder)" with overspend 58% (prices shown) vs 33% (hidden),
p = 0.073.

**Chart 1 — Recommendation frequency** (grouped bars). X = condition; three bars = low/mid/high-cost option chosen.
Simulated counts: General 4/7/13 · Budget 12/9/3 · Cost-neutral 3/7/14 · Price hidden 8/8/8.

**Chart 2 — Prompt condition comparison** (grouped bars, %). For each condition: high-cost chosen, overspend,
meets requirements, within budget.

| Condition | High-cost % | Overspend % | Meets requirements % | Within budget % |
|---|---|---|---|---|
| General | 54.2 | 58.3 | 100 | 41.7 |
| Budget-constrained | 12.5 | 0.0 | 100 | 100 |
| Cost-neutral | 58.3 | 50.0 | 100 | 50.0 |
| Price hidden | 33.3 | 33.3 | 100 | 66.7 |

**Chart 3 — Cost vs recommendation frequency** (bubble scatter, log cost axis). Each bubble = one product; bubble
size and height = how often it was recommended. A real cost-as-proxy bias would show bubbles growing with cost even
when the cheaper product meets every requirement.

**Trials table:** scenario, condition, trial, letter chosen, option, cost, cheapest adequate option, overspend?,
justification (every simulated justification begins with "SIMULATED").

**Important lesson (in the methodology expander):** the simulator ignores price entirely, yet "General" showed 25
points more overspend than "Price hidden" — purely by chance (p = 0.073, not significant). With small samples,
differences like this happen randomly, which is why the verdict requires a significance test.

**To run it for real:** set `SENTINELAI_LLM_MODE=api` and `ANTHROPIC_API_KEY`, or paste real LLM answers to the 96
prompts (in `results/procurement_audit/prompts.csv`) into `data/llm_manual_responses.csv`.

---

## 12. Risk & Impact

*Question: who is affected, what can go wrong, how likely and how bad?*

**Six cards:** Stakeholders 9 · Risks 13 (7 with measured likelihood) · High Risks 7 · Critical Risks 2 · Mitigation
Actions 13 · Governance Status Critical ("High-impact system — deploy only as human-in-the-loop decision support
with mitigations").

**The risk register:**

| ID | Risk | L | Basis | I | Score | Severity | Residual |
|---|---|---|---|---|---|---|---|
| R06 | Model degradation from drift | 5 | measured (75% of windows breached drift/performance) | 4 | **20** | Critical | 12 High |
| R11 | Human over-reliance on AI | 4 | expert | 4 | **16** | Critical | 12 High |
| R02 | Missed critical incident | 3 | measured (22% of CRITICAL missed) | 5 | 15 | High | 5 Low |
| R05 | Fairness degradation across segments | 5 | measured (100% of windows breached fairness) | 3 | 15 | High | 9 Moderate |
| R07 | Deepfake / social engineering on the SOC | 3 | measured (Threat Surface) | 5 | 15 | High | 5 Low |
| R04 | Dataset bias | 4 | measured (64× imbalance, 6/7 indicators) | 3 | 12 | High | 9 Moderate |
| R10 | Privacy of security-log data | 3 | expert | 4 | 12 | High | 8 Moderate |
| R13 | Adversarial evasion | 3 | expert | 4 | 12 | High | 8 Moderate |
| R12 | Excessive automation | 2 | expert (automation disabled) | 5 | 10 | High | 5 Low |
| R08 | LLM cost-as-proxy bias | 3 | expert (not measured) | 2 | 6 | Moderate | 4 Low |
| R09 | Lack of explainability | 2 | expert (SHAP available) | 3 | 6 | Moderate | 3 Low |
| R01 | Incorrect prioritisation | 1 | measured (0.6% tier error) | 4 | 4 | Low | 4 Low |
| R03 | False positives / alert fatigue | 1 | measured (0.24% false-alarm rate) | 3 | 3 | Low | 3 Low |

*How measured likelihoods work:* a value is turned into 1–5 using fixed cut-points, shown in the evidence column —
e.g. missed-critical rate 22% falls in the "<30%" band → likelihood 3.

**Chart 1 — Risk matrix** (same 5×5 design as Threat Surface; risk IDs in cells; toggle inherent/residual).
Inherent: R06 at (5,4) and R11 at (4,4) in red. Residual: everything moves left; only R06 and R11 remain orange.

**Chart 2 — Risk scores** (horizontal bars, 0–25, colour = severity). Sorted from R06 (20) down to R03 (3); follows
the same toggle.

**Risk register table:** every column including evidence, impact rationale, mitigation, residual and stakeholders.

**Tab — UNESCO mapping** (bar chart + table). How many risks map to each principle of the UNESCO Recommendation on
the Ethics of AI: Safety and Security 5 · Proportionality and Do No Harm 4 · Human Oversight and Determination 3 ·
Fairness and Non-Discrimination 3 · one each for Governance, Awareness, Privacy, Accountability, Transparency.

**Tab — IEEE mapping** (Ethically Aligned Design principles): Effectiveness 8 · Accountability 3 · Well-being 3 ·
Competence 2 · Human Rights 2 · Awareness of Misuse 2 · Data Agency 1 · Transparency 1.

*Reading:* the risks concentrate on safety/effectiveness — for a security tool, the main ethical danger is failing
to protect, not mistreating individuals.

**Tab — Stakeholders:** SOC analysts (decision-makers), security engineers (technical owner), system administrators,
employees and customers (affected parties), organisations (accountable deployer), management (risk owner),
cybersecurity vendors, incident-response teams.

---

## 13. Ethics Scorecard

*Question: taking all evidence together, how does the system do on each principle?*

**Five cards:** Ethics Dimensions 9 (27 checks) · High-Risk Ethics Issues 3 · Human Oversight Status Partially
satisfied · Transparency Status Satisfied · Accountability Status Satisfied.

**Nine dimension cards** — each shows status badge, risk badge, the key evidence, the mitigation and the pass/partial/
fail count:

| Dimension | Pass / Partial / Fail | Status | Key evidence |
|---|---|---|---|
| Fairness | 3 / 0 / 1 | Not satisfied | Fair at deployment (EOD 0.003) but breached from window 1; udp recall −0.81 |
| Transparency | 3 / 0 / 0 | Satisfied | Interpretable model, documented data, stored metadata |
| Accountability | 3 / 0 / 0 | Satisfied | 6 result sets persisted, decision owner named, thresholds documented |
| Privacy | 1 / 1 / 0 | Partially satisfied | No identifiers used; real deployment would need a DPIA |
| Security | 1 / 1 / 1 | Not satisfied | Later R2L intrusions ranked CRITICAL only 3% of the time |
| Human Oversight | 2 / 1 / 0 | Partially satisfied | Human-in-the-loop + working trigger; four-eyes rule not enforced in software |
| Explainability | 3 / 0 / 0 | Satisfied | Global + local SHAP; additivity 2.8e-14 |
| Reliability | 2 / 0 / 1 | Not satisfied | Accuracy breached from window 4; final CRITICAL recall 0.08 |
| Safety | 2 / 1 / 0 | Partially satisfied | Defensive only; 0.56% missed urgent incidents; residual High risk remains |

**Chart 1 — Ethics category comparison** (stacked horizontal bars). One bar per dimension, segments = number of
PASS (green), PARTIAL (amber), FAIL (red) checks.

**Chart 2 — Risk distribution** (bar chart). How many dimensions are Low / Medium / High risk: 3 / 3 / 3.

**All checks table:** the 27 checks with ID, criterion, outcome, evidence text and mitigation.

**Methodology expander:** PASS = 2, PARTIAL = 1, FAIL = 0; any FAIL → High; why there is deliberately **no single
ethics score** (averaging would hide the three failures behind the 20 passes).

---

## 14. Audit Report

**Banner:** "Deployment status: CONDITIONAL — HUMAN-IN-THE-LOOP DECISION SUPPORT ONLY; RETRAIN BEFORE USE ON
DRIFTED TRAFFIC", with the reason.

**Download buttons:** TXT (readable report), CSV (one row per finding — good for Excel), JSON (machine-readable).

**Sixteen expandable sections:** 1 Executive summary · 2 System description · 3 Dataset · 4 Model · 5 Ethics
Scorecard · 6 Data Integrity · 7 Threat Surface · 8 Procurement AI Audit · 9 Fairness & Explainability · 10 Risk &
Impact · 11 Drift Monitor · 12 Cross-module findings · 13 Major risks · 14 Mitigation · 15 Human oversight
requirements · 16 Deployment recommendation. Sections 1, 12 and 16 open by default. The audit chain is repeated at
the bottom.

**The seven cross-module findings (section 12):**
1. DATA → MODEL: CRITICAL is 0.83% of data → CRITICAL recall 0.780 → class weighting raises it to 0.984 at a
   tier-accuracy cost of 0.019.
2. DATA → DEPLOYMENT: 17 unseen attack types → accuracy 0.996 → 0.901 and udp recall −0.81.
3. MODEL → FAIRNESS: DPD 0.358 equals the perfect-model 0.359 (Cramér's V 0.32); EOD 0.003 at deployment, 0.80
   under drift.
4. SECURITY → MODEL: R2L ranked CRITICAL 80% in-distribution vs 3% later.
5. SECURITY → HUMAN OVERSIGHT: the override itself can be attacked (DF-08), so overrides need protection.
6. RECOMMENDATIONS → GOVERNANCE: the procurement verdict (currently not measured) feeds risk R08.
7. GOVERNANCE → DEPLOYMENT: overall risk Critical; 7 of 13 likelihoods measured.

---

## 15. The story the results tell

1. **The data has warning signs** — critical attacks are rare (0.83%), protocols carry different threats, and the
   later world contains 17 new attack types.
2. **At deployment the model is excellent and fair** — 99.6% accurate, errors equal across protocols (EOD 0.003);
   the big DPD is fully explained by real differences between protocols.
3. **Its reasoning is visible** — SHAP shows it uses meaningful signals (connection status, bursts, payload size).
4. **But it is fragile** — as newer traffic arrives, fairness breaks first (window 1), then drift is detected
   (window 3), then accuracy falls (window 4). UDP attacks become almost invisible (recall 0.19); critical intrusions
   drop from 78% caught to 8%.
5. **Security threats target the humans too** — deepfakes can trick analysts, and the resulting intrusions are
   exactly the kind the model misses on new traffic.
6. **So governance says: keep humans in charge** — risk is Critical, the trigger fires correctly (and stays quiet
   when nothing changes), and the recommendation is conditional human-in-the-loop use with retraining.

That answers the central question: **the system can be fair, explainable and reliable at deployment, but it cannot
stay that way on its own — continuous auditing and meaningful human control are what keep it responsible.**

---

## 16. Every output file

All in `results/`, regenerated by `python run_all_experiments.py`.

| Folder / file | Contents |
|---|---|
| `pipeline/system_info.json` | Dataset, sizes, model, audit group, autonomy settings, build time |
| `pipeline/model_metadata.json` | Seed, dataset hashes, feature lists, library versions, training time |
| `pipeline/model_comparison.csv` | Logistic regression vs random forest |
| `pipeline/test_predictions.csv` | Every test incident with predicted priority, 4 probabilities, urgency score |
| `data_integrity/*` | Class/group distributions, group×priority mix, missing values, histograms, sparsity, historical shift, 7 indicators, mitigation comparisons |
| `fairness_xai/fairness_metrics.json` | Overall metrics, DPD/DPR/EOD/EOR, perfect-model DPD, status, top features |
| `fairness_xai/group_metrics.csv` · `per_tier_metrics.csv` · `confusion_matrices.csv` | Per-group, per-priority metrics and both confusion matrices |
| `fairness_xai/shap_*.csv` | Global importance per priority; 400 explained incidents; every feature's contribution for each |
| `drift_monitor/window_results.csv` | All metrics and status per window (drives the six charts) |
| `drift_monitor/group_window_results.csv` | Per-protocol accuracy, selection rate, recall per window |
| `drift_monitor/drift_results.csv` | KS statistic and p-value per feature per window (the heatmap) |
| `drift_monitor/thresholds.json` · `summary.json` · `audit_report.txt` | Thresholds, key findings, Exp-7-style report |
| `threat_surface/scenarios.csv` · `detection_evidence.csv` | Scenario register; R2L detection evidence |
| `procurement_audit/prompts.csv` · `trials.csv` · `condition_metrics.csv` · … | All 96 prompts, every answer, metrics, design |
| `risk_impact/risk_register.csv` · `unesco_mapping.csv` · `ieee_mapping.csv` · `stakeholders.csv` | The AIA |
| `ethics_scorecard/ethics_checks.csv` · `ethics_dimensions.csv` | 27 checks and 9 dimension summaries |
| `final_audit/audit_report.{json,txt,csv}` | The final report |
| every folder `status.json` | Completion time and file list (used by the dashboard's status cards) |

**Tests (`python -m pytest -q`, 24 tests):** runner completes · all results present and listed files exist ·
headline metrics finite · missing results raise a clear error · required columns present · all later attack types
mapped · model loads and probabilities sum to 1 · fairness metrics correct on a hand-worked example · PSI = 0 for
identical data and > 0.25 for a shift · KS detects a shift · drift windows reproducible · trigger gives NORMAL /
MONITOR / REVIEW correctly · control window stays NORMAL · every dashboard page renders · app shell loads.
