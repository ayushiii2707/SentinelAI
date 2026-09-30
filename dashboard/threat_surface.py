"""Threat Surface page: Deepfake & Social Engineering Security Audit."""
import altair as alt
import pandas as pd
import streamlit as st

import config
from dashboard import components as ui
from dashboard.components import C, J


def risk_matrix(df: pd.DataFrame, lk: str, im: str, label: str, color_field: str):
    """5x5 likelihood x impact grid coloured by severity band, with labelled points."""
    grid = pd.DataFrame([{"likelihood": l, "impact": i, "band": config.severity_for(l * i)}
                         for l in range(1, 6) for i in range(1, 6)])
    bg = alt.Chart(grid).mark_rect(opacity=0.22, stroke=ui.SURFACE, strokeWidth=2).encode(
        x=alt.X("likelihood:O", title="Likelihood (1 rare – 5 almost certain)", sort="ascending"),
        y=alt.Y("impact:O", title="Impact (1 negligible – 5 severe)", sort="descending"),
        color=alt.Color("band:N", scale=ui.scale_for(ui.SEVERITY_COLORS), title="Severity band"))
    pts = df.copy()
    pts["n"] = pts.groupby([lk, im]).cumcount()
    pts["dx"] = (pts["n"] % 3) * 16 - 16
    pts["dy"] = (pts["n"] // 3) * 14 - 7
    pts = pts.rename(columns={lk: "likelihood", im: "impact"})
    points = alt.Chart(pts).mark_text(fontWeight="bold", fontSize=11, color=ui.INK).encode(
        x=alt.X("likelihood:O"), y=alt.Y("impact:O", sort="descending"), text=f"{label}:N",
        xOffset="dx:Q", yOffset="dy:Q", tooltip=[label, "likelihood", "impact", color_field])
    return bg + points


def render():
    s = J("threat_surface", "summary")
    sc, ev = C("threat_surface", "scenarios"), C("threat_surface", "detection_evidence")
    ui.page_header("Security & Governance", "Threat Surface",
                   "Deepfake and social-engineering vulnerability assessment (defensive only): how AI-generated media could be used "
                   "against the SOC and its human-in-the-loop, and whether the resulting intrusions stay visible to SentinelAI.")
    st.warning(s["scope_note"])
    ui.card_row([
        {"label": "Scenarios Evaluated", "value": s["scenarios_evaluated"]},
        {"label": "High-Risk Scenarios", "value": s["high_risk_scenarios"], "caption": f"{s['critical_scenarios']} Critical"},
        {"label": "Average Risk", "value": f"{s['average_risk']:.1f} / 25", "caption": f"Residual after controls {s['average_residual_risk']:.1f}"},
        {"label": "Highest Risk Scenario", "value": s["highest_risk_scenario"], "small": True, "caption": f"Score {s['highest_risk_score']}"},
        {"label": "Mitigation Coverage", "value": f"{s['mitigation_coverage_pct']:.0f}%", "caption": "Residual severity Low/Moderate"},
    ])
    ui.insight(title="ⓘ  What this page and its cards mean", bullets=[
        "<b>The threat:</b> attackers can now use AI to fake a boss's voice, a video call or a convincing email. Instead "
        "of hacking the computer, they trick the <i>people</i> — including the analysts who make SentinelAI's final "
        "decisions. This page lists such scenarios and rates how dangerous each one is.",
        "<b>Risk score</b> = likelihood (1 rare – 5 almost certain) × impact (1 minor – 5 severe), so 1–25. "
        "Low ≤ 5, Moderate 6–9, High 10–15, Critical 16+.",
        f"<b>Scenarios Evaluated {s['scenarios_evaluated']}</b> and <b>High-Risk {s['high_risk_scenarios']}</b> — every "
        f"scenario scored High or Critical before any protection ({s['critical_scenarios']} Critical).",
        f"<b>Average Risk {s['average_risk']:.1f} / 25</b> — drops to {s['average_residual_risk']:.1f} once the recommended "
        "controls (call-back checks, stronger login methods, a second approver) are in place.",
        f"<b>Highest Risk</b> — {s['highest_risk_scenario']}: a cloned executive voice asking for a firewall exception "
        "or payment.",
        f"<b>Mitigation Coverage {s['mitigation_coverage_pct']:.0f}%</b> — share of scenarios brought down to Low or "
        "Moderate by the controls.",
    ])

    a, b = st.columns([1.2, 1])
    with a:
        st.markdown("#### Risk matrix")
        view = st.radio("Show", ["Inherent risk", "Residual risk (after controls)"], horizontal=True, key="e3_view")
        lk = "likelihood" if view == "Inherent risk" else "residual_likelihood"
        ui.chart(risk_matrix(sc, lk, "impact", "id", "scenario"), 360)
        ui.insight(
            shows="Each scenario (DF-01 … DF-08) placed on a grid by how likely it is (left → right) and how much damage "
                  "it would do (bottom → top).",
            read="The background colour of a square is its danger level: green Low, amber Moderate, orange High, red "
                 "Critical. Switch to 'Residual' to see where each scenario lands once its controls are in place. Hover "
                 "an ID for the scenario name.",
            result="Before controls, everything sits in the orange/red corner. After controls most move into green or "
                   "amber — only DF-01 (executive voice impersonation) stays High.")
    with b:
        st.markdown("#### Is the resulting intrusion caught?")
        c = alt.Chart(ev).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, color=ui.SERIES[0]).encode(
            x=alt.X("dataset:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("ranked_critical_pct:Q", title="R2L intrusions ranked CRITICAL (%)", scale=alt.Scale(domain=[0, 100])),
            tooltip=["dataset", "r2l_incidents", alt.Tooltip("ranked_critical_pct:Q", format=".1f"),
                     alt.Tooltip("ranked_low_pct:Q", format=".1f")])
        t = alt.Chart(ev).mark_text(dy=-8, color=ui.INK2).encode(x="dataset:N", y="ranked_critical_pct:Q",
                                                                  text=alt.Text("ranked_critical_pct:Q", format=".1f"))
        ui.chart(c + t, 300)
        ui.insight(
            shows="If a trick succeeds, the attacker typically logs in from outside — a 'remote-to-local' (R2L) break-in. "
                  "This chart shows what share of such break-ins SentinelAI ranks CRITICAL.",
            read="Left bar = break-ins similar to the training data; right bar = break-ins in the newer traffic.",
            result=f"{s['r2l_critical_in_distribution_pct']:.0f}% are caught on familiar data but only "
                   f"<b>{s['r2l_critical_later_pct']:.0f}%</b> on newer traffic — {s['r2l_low_later_pct']:.0f}% are ranked LOW. "
                   "So SentinelAI cannot be the defence against deepfake attacks; human checks and procedures must be.")

    st.markdown("#### Scenario register")
    st.caption("Every scenario in full: how the attack works (Attack Vector), who is targeted, its scores, what would "
               "happen (consequence), how to spot it (detection controls), what to do about it (Mitigation) and the risk "
               "left afterwards. DF-08 is special — it attacks the human reviewer who is supposed to be the safeguard.")
    st.dataframe(sc[["id", "scenario", "attack_vector", "affected_stakeholder", "likelihood", "impact", "risk", "severity",
                     "consequence", "detection_controls", "mitigation", "residual_risk", "residual_severity"]]
                 .rename(columns={"attack_vector": "Attack Vector", "likelihood": "Likelihood", "impact": "Impact",
                                  "risk": "Risk", "mitigation": "Mitigation"}),
                 hide_index=True, width="stretch")
    with st.expander("Methodology"):
        st.markdown("- Risk = likelihood × impact (1–25); bands Low ≤ 5, Moderate ≤ 9, High ≤ 15, Critical ≥ 16 "
                    "(same scale as Risk & Impact).")
        st.markdown("- Likelihood and impact are expert judgements; the rationale for each is stored in `scenarios.csv`.")
        st.markdown("- Residual likelihood = max(1, likelihood − control strength), assuming the listed controls are implemented.")
        st.markdown("- Media-forensic cues (lighting, blinking, lip-sync, texture/sharpness "
                    "statistics) are reused as detection controls for video/image scenarios.")
        st.markdown("- Nothing in this module generates synthetic media.")
