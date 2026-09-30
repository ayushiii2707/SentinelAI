"""SentinelAI dashboard entry point:  streamlit run app.py

The dashboard only READS result files produced by `python run_all_experiments.py`.
"""
from pathlib import Path

import streamlit as st

import config
from core import result_store
from dashboard import (components as ui, data_integrity, drift_monitor, ethics_scorecard, fairness_xai,
                       final_report, incident_queue, landing, overview, procurement_audit, risk_impact,
                       threat_surface)

ASSETS = Path(__file__).parent / "dashboard" / "assets"
st.set_page_config(page_title="SentinelAI — Responsible AI Audit", page_icon=str(ASSETS / "icon.svg"),
                   layout="wide")
ui.inject_css()
st.logo(str(ASSETS / "logo.svg"), icon_image=str(ASSETS / "icon.svg"), size="large")


def guarded(fn):
    """Wrap a page so missing results show a helpful message instead of a traceback."""
    def page():
        if result_store.status("pipeline")["status"] != "COMPLETE":
            ui.missing_results()
            return
        try:
            fn()
        except ui.Missing as m:
            ui.missing_results(str(m))
    page.__name__ = fn.__name__ if fn.__name__ != "render" else fn.__module__.split(".")[-1]
    return page


RENDER = {"data_integrity": data_integrity.render, "fairness_xai": fairness_xai.render,
          "drift_monitor": drift_monitor.render, "threat_surface": threat_surface.render,
          "procurement_audit": procurement_audit.render, "risk_impact": risk_impact.render,
          "ethics_scorecard": ethics_scorecard.render}

command_center = st.Page(guarded(overview.render), title="Command Center", icon=":material/dashboard:",
                         url_path="command-center")


def home():
    landing.render(command_center)


home_page = st.Page(guarded(home), title="Home", icon=":material/shield:", url_path="home", default=True)

sections = {"Welcome": [home_page], "Operations": [
    command_center,
    st.Page(guarded(incident_queue.render), title="Incident Queue", icon=":material/format_list_numbered:",
            url_path="incident-queue"),
]}
for key, meta in config.MODULES.items():
    sections.setdefault(meta["section"], []).append(
        st.Page(guarded(RENDER[key]), title=meta["name"], icon=meta["icon"], url_path=key.replace("_", "-")))
sections["Reporting"] = [st.Page(guarded(final_report.render), title="Audit Report", icon=":material/description:",
                                 url_path="audit-report")]

nav = st.navigation(sections)

with st.sidebar:
    st.markdown(f'<div class="sa-sub" style="margin:-6px 0 10px 2px">{config.PROJECT_SUBTITLE}</div>',
                unsafe_allow_html=True)
    status = result_store.status("pipeline")
    if status["status"] == "COMPLETE":
        info = result_store.load_json("pipeline", "system_info")
        st.divider()
        st.markdown(f'<div class="sa-muted" style="line-height:1.7">'
                    f'<b style="color:{ui.INK2}">Dataset</b><br>{info["dataset"]["name"]} · {info["total_incidents"]:,} incidents<br>'
                    f'<b style="color:{ui.INK2}">Model</b><br>{info["model"]}<br>'
                    f'<b style="color:{ui.INK2}">Audit group</b><br>{info["audit_group"]} (operational, not demographic)<br>'
                    f'<b style="color:{ui.INK2}">Last run</b><br>{status["completed_at"].replace("T", " ").replace("+00:00", " UTC")}'
                    f'</div>', unsafe_allow_html=True)

nav.run()
