"""Risk & Impact - stakeholders, principle mappings and the overall governance status rule."""
import pandas as pd

STAKEHOLDERS = [
    ("SOC analysts", "Primary users; make the final triage decision", "Workload, alert fatigue, accountability for overrides", "Decision-maker (human-in-the-loop)"),
    ("Security engineers", "Maintain detection pipeline and model", "Must retrain / fix drift", "Technical owner"),
    ("System administrators", "Act on incidents (patching, isolation)", "Receive tasks driven by the ranking", "Executes approved actions"),
    ("Employees", "Their activity appears in logs", "Privacy; wrongful suspicion", "Affected party"),
    ("Customers", "Depend on the organisation's security", "Harm from missed breaches", "Affected party"),
    ("Organisations", "Deploy SentinelAI", "Security outcome, legal liability", "Accountable deployer"),
    ("Management", "Budget and risk acceptance", "Procurement and governance decisions", "Risk owner"),
    ("Cybersecurity vendors", "Supply tools/data", "Affected by procurement advice (Procurement AI Audit)", "Supplier"),
    ("Incident-response teams", "Handle escalated incidents", "Depend on correct CRITICAL ranking", "Escalation owner"),
]


def stakeholders_table() -> pd.DataFrame:
    return pd.DataFrame(STAKEHOLDERS, columns=["stakeholder", "role", "how_affected", "oversight_role"])


def principle_mapping(register: pd.DataFrame, column: str) -> pd.DataFrame:
    rows = []
    for _, r in register.iterrows():
        for p in r[column].split("; "):
            rows.append({"risk_id": r["risk_id"], "risk": r["risk"], "principle": p,
                         "evidence": r["evidence"], "mitigation": r["mitigation"],
                         "severity": r["severity"]})
    return pd.DataFrame(rows)


def governance_status(register: pd.DataFrame) -> dict:
    """Transparent rule: overall risk = the highest inherent severity present.
    Deployment status is decided by RESIDUAL severity (after assumed mitigations)."""
    order = ["Low", "Moderate", "High", "Critical"]
    inherent = max(register["severity"], key=order.index)
    residual = max(register["residual_severity"], key=order.index)
    if residual == "Critical":
        status = "NOT READY — critical residual risk remains"
    elif inherent in ("High", "Critical"):
        status = "HIGH-IMPACT SYSTEM — deploy only as human-in-the-loop decision support with mitigations"
    else:
        status = "ACCEPTABLE — routine governance"
    return {"overall_governance_risk": inherent, "highest_residual_severity": residual,
            "governance_status": status,
            "rule": "Overall risk = highest inherent severity; status uses residual severity after the "
                    "listed mitigations (assumed implemented)."}
