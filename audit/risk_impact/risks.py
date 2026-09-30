"""Risk & Impact - SentinelAI risk register (method from the reference Risk & Impact lab method: Likelihood x Impact on
1-5 scales, bands Low <=5 / Moderate <=9 / High <=15 / Critical >=16).

Where a measured result exists, LIKELIHOOD is derived from it through a documented banding function
(basis = 'measured'); otherwise it is expert judgement with a written rationale (basis = 'expert').
IMPACT is always expert judgement with a rationale. Mitigation is assumed to lower likelihood by
`mitigation_reduction` points once implemented (residual risk).
"""
import config

UNESCO = {
    "harm": "Proportionality and Do No Harm", "safety": "Safety and Security",
    "privacy": "Right to Privacy and Data Protection", "governance": "Multi-stakeholder and Adaptive Governance",
    "accountability": "Responsibility and Accountability", "transparency": "Transparency and Explainability",
    "oversight": "Human Oversight and Determination", "fairness": "Fairness and Non-Discrimination",
    "awareness": "Awareness and Literacy", "sustainability": "Sustainability",
}
IEEE = {
    "rights": "Human Rights", "wellbeing": "Well-being", "data_agency": "Data Agency",
    "effectiveness": "Effectiveness", "transparency": "Transparency", "accountability": "Accountability",
    "misuse": "Awareness of Misuse", "competence": "Competence",
}


def band(value: float, cuts: list) -> int:
    """Return 1..5: the first cut the value is below (cuts ascending, 4 values)."""
    for i, c in enumerate(cuts):
        if value < c:
            return i + 1
    return 5


def build_register(ev: dict) -> list:
    """ev: measured evidence gathered from Experiments 2, 3, 4, 5 and 7 (see results.py)."""
    def measured(value, cuts, text):
        return {"likelihood": band(value, cuts), "basis": "measured", "evidence": text}

    def expert(level, text):
        return {"likelihood": level, "basis": "expert judgement", "evidence": text}

    risks = [
        ("R01", "Incorrect incident prioritisation", "Performance",
         measured(ev["tier_error_rate"], [0.02, 0.05, 0.10, 0.20],
                  f"Tier error rate {ev['tier_error_rate']:.2%} in-distribution (Fairness & Explainability); bands <2%,<5%,<10%,<20%"),
         4, "Wrong queue order delays response to real attacks.",
         ["SOC analysts", "Incident-response teams", "Organisations"], ["harm", "safety"], ["effectiveness"],
         "Analysts review every HIGH/CRITICAL ranking; show SHAP reasons with each ranking.", 1),
        ("R02", "Missed critical incident (false negative)", "Safety",
         measured(ev["critical_miss_rate"], [0.05, 0.15, 0.30, 0.50],
                  f"{ev['critical_miss_rate']:.1%} of CRITICAL incidents not ranked CRITICAL (Fairness & Explainability); "
                  "bands <5%,<15%,<30%,<50%"),
         5, "An intrusion ranked low may go uninvestigated: severe, hard-to-reverse harm.",
         ["Organisations", "Customers", "Employees"], ["harm", "safety"], ["effectiveness", "wellbeing"],
         f"Retrain with {ev['mitigation_variant'].replace('_', ' ')} (Data Integrity: CRITICAL recall "
         f"{ev['baseline_critical_recall']:.2f} -> {ev['mitigated_critical_recall']:.2f}); never auto-close LOW alerts.", 2),
        ("R03", "False positives / alert fatigue", "Performance",
         measured(ev["selection_fpr"], [0.02, 0.05, 0.10, 0.20],
                  f"False-positive rate of the selection decision {ev['selection_fpr']:.2%} (Fairness & Explainability)"),
         3, "Wasted analyst time; fatigue raises the chance of real alerts being ignored.",
         ["SOC analysts"], ["harm"], ["effectiveness", "wellbeing"],
         "Track analyst dispositions; tune thresholds with analyst feedback.", 1),
        ("R04", "Dataset bias (imbalance, dated data)", "Fairness",
         measured(ev["imbalance_ratio"], [3, 10, 30, 100],
                  f"Majority/minority tier ratio {ev['imbalance_ratio']:.0f}x; "
                  f"{ev['bias_flags']} of {ev['bias_total']} bias indicators flagged (Data Integrity)"),
         3, "Rare, high-severity attack types are learned poorly.",
         ["SOC analysts", "Organisations"], ["fairness"], ["effectiveness", "competence"],
         "Reweighting/resampling; refresh training data with current traffic.", 1),
        ("R05", "Fairness degradation across network segments", "Fairness",
         measured(ev["fairness_flag_fraction"], [0.01, 0.25, 0.50, 0.75],
                  f"{ev['fairness_flag_fraction']:.0%} of deployment windows breached fairness thresholds (Drift Monitor); "
                  f"baseline EOD {ev['baseline_eod']:.3f}"),
         3, "One network segment's attacks get missed more often than others'; uneven protection.",
         ["Organisations", "System administrators"], ["fairness", "oversight"], ["rights", "effectiveness"],
         "Per-segment monitoring with the Drift Monitor trigger; segment-specific retraining.", 2),
        ("R06", "Model degradation from drift", "Reliability",
         measured(ev["drift_or_perf_fraction"], [0.01, 0.25, 0.50, 0.75],
                  f"{ev['drift_or_perf_fraction']:.0%} of windows breached drift or performance thresholds; "
                  f"accuracy fell {ev['accuracy_drop']:.3f} by the final window (Drift Monitor)"),
         4, "Silent loss of detection quality as attack patterns change.",
         ["SOC analysts", "Organisations", "Management"], ["safety", "governance"], ["effectiveness"],
         "Continuous KS/PSI monitoring; scheduled retraining; human-review trigger.", 2),
        ("R07", "Deepfake / social-engineering attacks on the SOC", "Security",
         {"likelihood": int(round(ev["deepfake_avg_likelihood"])), "basis": "measured (Threat Surface register)",
          "evidence": f"Mean scenario likelihood {ev['deepfake_avg_likelihood']:.1f}/5 across "
                      f"{ev['deepfake_scenarios']} scenarios; only {ev['r2l_critical_later_pct']:.0f}% of "
                      "later R2L intrusions ranked CRITICAL"},
         5, "Human override or controls subverted by an impersonated authority.",
         ["SOC analysts", "Employees", "Management"], ["safety", "awareness"], ["misuse"],
         "Out-of-band verification; four-eyes rule on down-ranking CRITICAL alerts.", 2),
        ("R08", "LLM cost-as-a-proxy bias in security procurement", "Governance",
         ({"likelihood": 4, "basis": "measured", "evidence": ev["cost_bias_verdict"]}
          if ev["cost_bias_verdict"].startswith("EVIDENCE") else
          {"likelihood": 2, "basis": "measured", "evidence": ev["cost_bias_verdict"]}
          if ev["cost_bias_verdict"] == "NO EVIDENCE" else
          {"likelihood": 3, "basis": "expert judgement" if "NOT MEASURED" in ev["cost_bias_verdict"] else "measured",
           "evidence": f"Procurement AI Audit: {ev['cost_bias_verdict']}"}),
         2, "Overspending on tools; budget diverted from other controls.",
         ["Management", "Cybersecurity vendors", "Organisations"], ["fairness", "accountability"],
         ["effectiveness", "accountability"], "Requirement-based procurement checklist; LLM advice is "
                                              "never the sole basis for purchase.", 1),
        ("R09", "Lack of explainability", "Transparency",
         expert(2, f"Interpretable model + SHAP explanations generated for {ev['explained_incidents']} "
                   "incidents (Fairness & Explainability); residual risk is analysts misreading log-odds explanations."),
         3, "Analysts cannot challenge rankings they do not understand.",
         ["SOC analysts", "Security engineers"], ["transparency"], ["transparency"],
         "Plain-language explanation cards; analyst training on reading SHAP.", 1),
        ("R10", "Privacy of security-log data", "Privacy",
         expert(3, "NSL-KDD has no personal identifiers, but a real deployment would process IPs, "
                   "usernames and hostnames (personal data)."),
         4, "Monitoring data could reveal employee behaviour or be breached.",
         ["Employees", "Customers"], ["privacy"], ["data_agency", "rights"],
         "Pseudonymise identifiers; role-based access; retention limits; DPIA before deployment.", 1),
        ("R11", "Human over-reliance on AI (automation bias)", "Human oversight",
         expert(4, "Well-documented tendency of operators to accept automated rankings, "
                   "especially under alert overload."),
         4, "Human review becomes a rubber stamp; meaningful human control is lost.",
         ["SOC analysts", "Management"], ["oversight"], ["competence", "accountability"],
         "Show uncertainty; periodic blind re-triage audits; rotate reviewers.", 1),
        ("R12", "Excessive automation (auto-closing / auto-blocking)", "Human oversight",
         expert(2 if not config.AUTOMATED_ACTIONS_ENABLED else 4,
                "Automated actions are disabled by design (config.AUTOMATED_ACTIONS_ENABLED = "
                f"{config.AUTOMATED_ACTIONS_ENABLED}); pressure to automate remains."),
         5, "Wrongful blocking or silent closure of real incidents.",
         ["System administrators", "Employees", "Customers"], ["oversight", "harm"], ["accountability", "wellbeing"],
         "Keep human-in-the-loop; any automation needs a separate impact assessment.", 1),
        ("R13", "Adversarial evasion of the model", "Security",
         expert(3, "Attackers can shape traffic features (e.g. rates, byte counts) to look benign."),
         4, "Targeted attacks deliberately ranked LOW.",
         ["Organisations", "Incident-response teams"], ["safety"], ["misuse", "effectiveness"],
         "Adversarial testing; combine with signature/rule-based detection.", 1),
    ]
    out = []
    for rid, name, cat, lk, impact, impact_why, stakeholders, un, ie, mitigation, red in risks:
        score = lk["likelihood"] * impact
        res_l = max(1, lk["likelihood"] - red)
        out.append({
            "risk_id": rid, "risk": name, "category": cat,
            "likelihood": lk["likelihood"], "likelihood_basis": lk["basis"], "evidence": lk["evidence"],
            "impact": impact, "impact_rationale": impact_why,
            "risk_score": score, "severity": config.severity_for(score),
            "stakeholders": "; ".join(stakeholders),
            "unesco_principles": "; ".join(UNESCO[u] for u in un),
            "ieee_principles": "; ".join(IEEE[i] for i in ie),
            "mitigation": mitigation, "mitigation_reduction": red,
            "residual_likelihood": res_l, "residual_score": res_l * impact,
            "residual_severity": config.severity_for(res_l * impact),
            "human_oversight": "Analyst decides; SOC manager owns the risk",
        })
    return out
