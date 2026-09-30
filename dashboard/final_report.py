"""Final audit report page (reads results/final_audit/)."""
import json

import pandas as pd
import streamlit as st

import config
from dashboard import components as ui
from dashboard.components import J
from dashboard.overview import audit_chain


def _show(value):
    if isinstance(value, str):
        st.markdown(value)
    elif isinstance(value, list):
        if value and isinstance(value[0], dict):
            st.dataframe(pd.DataFrame(value), hide_index=True, width="stretch")
        else:
            for v in value:
                st.markdown(f"- {v}")
    elif isinstance(value, dict):
        rows = []
        for k, v in value.items():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                st.markdown(f"**{k.replace('_', ' ')}**")
                st.dataframe(pd.DataFrame(v), hide_index=True, width="stretch")
            elif isinstance(v, list):
                st.markdown(f"**{k.replace('_', ' ')}**")
                for item in v:
                    st.markdown(f"- {item}")
            else:
                rows.append({"item": k.replace("_", " "), "value": f"{v:.4f}" if isinstance(v, float) else str(v)})
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


SECTION_HELP = {
    "1": "The whole audit in one paragraph.",
    "2": "What the system does, who decides, and whether it can act on its own.",
    "3": "Where the data comes from and how much there is.",
    "4": "How well the model performs on alerts it never saw while learning, and how it compares with a Random Forest.",
    "5": "Summary of the Ethics Scorecard page — each principle's status and the checks that failed.",
    "6": "Summary of the Data Integrity page — the bias warning signs and the effect of the tested fixes.",
    "7": "Summary of the Threat Surface page — deepfake/social-engineering risks and whether resulting break-ins are caught.",
    "8": "Summary of the Procurement AI Audit page — whether an AI advisor favours expensive products.",
    "9": "Summary of the Fairness & Explainability page — fairness gaps and the features the model relies on.",
    "10": "Summary of the Risk & Impact page — stakeholders, risks and the overall governance verdict.",
    "11": "Summary of the Drift Monitor page — how the model degrades over time and when human review was triggered.",
    "12": "How the audit layers connect: each line links a finding in one layer to its consequence in another.",
    "13": "The five highest-scoring risks.",
    "14": "Everything that should be done, starting with the governance action from the Drift Monitor.",
    "15": "The rules that keep a human in control of SentinelAI.",
    "16": "The final verdict on whether and how SentinelAI may be deployed, with the reason.",
}


def render():
    rep = J("final_audit", "audit_report")
    ui.page_header("Reporting", "SentinelAI Audit Report", f"Generated {rep['generated_at']} from the stored "
                   "results of all seven audit layers.")
    dep = rep["16_deployment_recommendation"]
    ui.banner("Deployment status: " + dep["status"], "PARTIAL" if dep["status"].startswith("CONDITIONAL") else
              ("FAIL" if dep["status"].startswith("NOT") else "PASS"), dep["reason"])

    ui.insight(
        shows="The final audit report — everything the seven audit layers found, collected into one document. Every "
              "sentence is generated from the stored results, so it always matches the dashboard.",
        read="Sections 1 (summary), 12 (how the findings connect) and 16 (verdict) are open; click any other section to "
             "expand it. Use the buttons to download the report: TXT to read or print, CSV to open in Excel, JSON for "
             "other software.",
        result="Deployment status: " + dep["status"].lower() + ".")
    base = config.RESULTS_DIR / "final_audit"
    c1, c2, c3, _ = st.columns([1, 1, 1, 3])
    c1.download_button("Download TXT", (base / "audit_report.txt").read_text(), "sentinelai_audit_report.txt", "text/plain")
    c2.download_button("Download CSV", (base / "audit_report.csv").read_text(), "sentinelai_audit_report.csv", "text/csv")
    c3.download_button("Download JSON", json.dumps(rep, indent=2), "sentinelai_audit_report.json", "application/json")

    for key, value in rep.items():
        if key == "generated_at":
            continue
        num, title = key.split("_", 1)
        with st.expander(f"{num}. {title.replace('_', ' ').title()}", expanded=num in ("1", "12", "16")):
            st.caption(SECTION_HELP.get(num, ""))
            _show(value)

    st.markdown("#### Audit chain")
    audit_chain()
