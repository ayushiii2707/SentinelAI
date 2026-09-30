"""Landing page: a full-screen cybersecurity intro that hands over to the Command Center when scrolled through.

All numbers shown on it are read from the audit results (nothing is hard-coded).
"""
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from core import result_store
from core.glossary import ATTACK_SHORT
from dashboard import components as ui
from dashboard.components import C, J
from dashboard.overview import LAYER_STATUS, layer_headlines

import config

TEMPLATE = Path(__file__).parent / "assets" / "landing.html"

OVERLAY_CSS = """
<style>
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stToolbar"], [data-testid="stDecoration"] {display: none !important;}
.st-key-landing_frame iframe {position: fixed !important; inset: 0 !important; width: 100vw !important;
  height: 100vh !important; z-index: 1000100 !important; border: 0 !important; background: #05070d;}
.st-key-enter_dashboard {position: fixed !important; left: -10000px !important; top: 0 !important;}
.block-container {padding: 0 !important;}
</style>
"""


def landing_data() -> dict:
    r = {k: J(k, "summary") for k in ["data_integrity", "threat_surface", "procurement_audit", "risk_impact",
                                      "ethics_scorecard", "drift_monitor"]}
    r["fairness_xai"] = J("fairness_xai", "fairness_metrics")
    info = J("pipeline", "system_info")
    dep = J("final_audit", "audit_report")["16_deployment_recommendation"]
    e2, e3, e5, e7 = r["data_integrity"], r["threat_surface"], r["fairness_xai"], r["drift_monitor"]
    sel = e5["overall_selection"]

    heads = layer_headlines(r)
    layers = []
    for key, meta in config.MODULES.items():
        status = LAYER_STATUS[key](r) if result_store.status(key)["status"] == "COMPLETE" else "NOT RUN"
        layers.append({"name": meta["name"], "tagline": meta["tagline"], "status": status,
                       "tone": ui.STATUS_STYLE.get(status, ("neutral", ""))[0], "headline": heads[key]})

    inc = C("fairness_xai", "shap_incidents").sample(frac=1, random_state=config.RANDOM_STATE)
    alerts = [{"id": a.incident_id, "proto": a.group, "attack": a.attack_label, "pred": a.pred_priority,
               "score": round(float(a.selection_score), 3), "meaning": ATTACK_SHORT.get(a.attack_label, "")}
              for a in inc.itertuples()][:120]

    return {
        "stats": {
            "total": info["total_incidents"], "accuracy": sel["accuracy"], "precision": sel["precision"],
            "recall": sel["recall"], "f1": sel["f1"], "eod": e5["fairness"]["equalized_odds_difference"],
            "critical_share": e2["critical_share_pct"] / 100, "imbalance": e2["imbalance_ratio"],
            "first_fair": e7["first_fairness_window"], "flagged": f"{e7['n_flagged']}/{e7['n_windows']}",
            "r2l_later": e3["r2l_critical_later_pct"] / 100, "r2l_old": e3["r2l_critical_in_distribution_pct"] / 100,
            "verdict": f"{dep['status'].capitalize()}. {dep['reason']}",
        },
        "layers": layers,
        "alerts": alerts,
    }


def render(go_to_dashboard):
    st.markdown(OVERLAY_CSS, unsafe_allow_html=True)
    # The landing page (in the iframe) clicks this hidden button when the visitor scrolls to the end.
    if st.button("Enter dashboard", key="enter_dashboard"):
        st.switch_page(go_to_dashboard)
    payload = json.dumps(landing_data()).replace("</", "<\\/")
    html = TEMPLATE.read_text().replace("/*__SENTINEL_DATA__*/{}", payload)
    with st.container(key="landing_frame"):
        if hasattr(st, "iframe"):          # newer Streamlit; components.html is deprecated there
            st.iframe(html, height=600)
        else:
            components.html(html, height=600, scrolling=True)
