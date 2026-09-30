"""Risk & Impact page: Algorithmic Impact Assessment."""
import altair as alt
import pandas as pd
import streamlit as st

from dashboard import components as ui
from dashboard.components import C, J
from dashboard.threat_surface import risk_matrix


def render():
    s = J("risk_impact", "summary")
    reg = C("risk_impact", "risk_register")
    ui.page_header("Security & Governance", "Risk & Impact",
                   "Algorithmic impact assessment of the whole SentinelAI system: stakeholders, likelihood × impact, "
                   "UNESCO and IEEE principle mapping and mitigations. Likelihoods are taken from measured results "
                   "wherever another audit layer measures the risk.")
    ui.card_row([
        {"label": "Stakeholders", "value": s["stakeholders"]},
        {"label": "Risks", "value": s["total_risks"], "caption": f"{s['measured_likelihoods']} with measured likelihood"},
        {"label": "High Risks", "value": s["high_risks"], "caption": "Score 10–15"},
        {"label": "Critical Risks", "value": s["critical_risks"], "caption": "Score ≥ 16"},
        {"label": "Mitigation Actions", "value": s["mitigation_actions"]},
        {"label": "Governance Status", "value": s["overall_governance_risk"], "status": s["overall_governance_risk"],
         "caption": s["governance_status"]},
    ])
    top = reg.sort_values("risk_score", ascending=False).iloc[0]
    ui.insight(title="ⓘ  What this page and its cards mean", bullets=[
        "<b>An impact assessment</b> asks: who could be affected by this AI system, what could go wrong, how likely is it, "
        "how bad would it be, and what do we do about it? It is the same method as the recruitment-AI assessment in the "
        "course, applied to SentinelAI.",
        f"<b>Stakeholders {s['stakeholders']}</b> — the groups affected: analysts, engineers, administrators, employees, "
        "customers, the organisation, management, vendors and incident responders (see the Stakeholders tab).",
        f"<b>Risks {s['total_risks']}</b> — each scored likelihood (1 rare – 5 almost certain) × impact (1 minor – 5 severe). "
        f"For {s['measured_likelihoods']} of them the likelihood comes from <i>measured</i> results of the other pages, "
        "not guesswork.",
        f"<b>High {s['high_risks']} / Critical {s['critical_risks']}</b> — High = score 10–15, Critical = 16–25.",
        f"<b>Mitigation Actions {s['mitigation_actions']}</b> — one concrete counter-measure per risk.",
        f"<b>Governance Status {s['overall_governance_risk']}</b> — the worst risk found. The top risk is "
        f"'{top['risk']}' (score {int(top['risk_score'])}). Verdict: {s['governance_status']}.",
    ])

    a, b = st.columns([1.2, 1])
    with a:
        st.markdown("#### Risk matrix")
        view = st.radio("Show", ["Inherent risk", "Residual risk (after mitigation)"], horizontal=True, key="e6_view")
        lk = "likelihood" if view == "Inherent risk" else "residual_likelihood"
        ui.chart(risk_matrix(reg, lk, "impact", "risk_id", "risk"), 380)
        ui.insight(
            shows="Each risk (R01–R13) placed by likelihood (left → right) and impact (bottom → top).",
            read="Square colour = danger level (green Low → red Critical). Hover an ID for its name. 'Residual' shows "
                 "where each risk lands after its mitigation.",
            result="Before mitigation R06 (model degradation from drift) and R11 (people over-trusting the AI) sit in "
                   "the red zone. After mitigation they remain the two highest (High), so they need ongoing attention.")
    with b:
        st.markdown("#### Risk scores")
        order = reg.sort_values("risk_score", ascending=False)
        col = "risk_score" if view == "Inherent risk" else "residual_score"
        sev = "severity" if view == "Inherent risk" else "residual_severity"
        c = alt.Chart(order).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4).encode(
            y=alt.Y("risk:N", sort=order["risk"].tolist(), title=None, axis=alt.Axis(labelLimit=230)),
            x=alt.X(f"{col}:Q", title="Likelihood × impact", scale=alt.Scale(domain=[0, 25])),
            color=alt.Color(f"{sev}:N", scale=ui.scale_for(ui.SEVERITY_COLORS), title="Severity"),
            tooltip=["risk_id", "risk", col, sev, "likelihood_basis"])
        ui.chart(c, 380)
        ui.insight(
            shows="Every risk ranked by its score (0–25), coloured by danger level; follows the same Inherent/Residual switch.",
            read="Longer bar = more serious. The colour and the legend name the level.",
            result="The biggest dangers are about the system failing to protect — degradation over time, over-reliance on "
                   "the AI, missed critical attacks — rather than about mistreating individuals.")

    st.markdown("#### Risk register")
    st.caption("The full assessment. likelihood_basis says whether the likelihood was measured or judged; evidence shows "
               "the number it came from; impact_rationale explains the impact score; residual_* is the risk left after "
               "the mitigation.")
    st.dataframe(reg[["risk_id", "risk", "category", "likelihood", "likelihood_basis", "evidence", "impact",
                      "impact_rationale", "risk_score", "severity", "mitigation", "residual_score", "residual_severity",
                      "stakeholders"]], hide_index=True, width="stretch")

    t1, t2, t3 = st.tabs(["UNESCO mapping", "IEEE mapping", "Stakeholders"])
    for tab, name, label in [(t1, "unesco_mapping", "UNESCO Recommendation on the Ethics of AI (2021)"),
                             (t2, "ieee_mapping", "IEEE Ethically Aligned Design (1st ed., 2019) — general principles")]:
        with tab:
            mp = C("risk_impact", name)
            cnt = mp.groupby("principle").size().reset_index(name="risks")
            c = alt.Chart(cnt).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, color=ui.SERIES[0]).encode(
                y=alt.Y("principle:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
                x=alt.X("risks:Q", title="Risks mapped", axis=alt.Axis(tickMinStep=1)), tooltip=["principle", "risks"])
            ui.chart(c, 40 + 26 * len(cnt))
            ui.insight(
                shows=f"How many SentinelAI risks touch each principle of the {label}.",
                read="These are international guidelines for ethical AI. Mapping risks to them shows which ethical "
                     "commitments are most at stake. Longer bar = more risks threaten that principle.",
                result="Safety/effectiveness dominates: for a security tool, the main ethical danger is failing to "
                       "protect people, with human oversight and fairness next.")
            st.dataframe(mp.rename(columns={"risk": "Risk", "principle": "Principle", "evidence": "Evidence",
                                            "mitigation": "Mitigation"})[["risk_id", "Risk", "Principle", "Evidence", "Mitigation"]],
                         hide_index=True, width="stretch")
    with t3:
        st.dataframe(C("risk_impact", "stakeholders"), hide_index=True, width="stretch")

    with st.expander("Methodology"):
        sc = s["scale"]
        st.markdown(f"- Likelihood: {sc['likelihood']}; impact: {sc['impact']}; score: {sc['score']}.")
        st.markdown("- Bands: Low ≤ 5, Moderate 6–9, High 10–15, Critical 16–25.")
        st.markdown("- **Measured likelihoods** are banded from experiment results (see the `evidence` column for the value "
                    "and cut-points). **Expert** likelihoods carry a written rationale.")
        st.markdown("- Residual likelihood = likelihood − mitigation reduction (1–2 points, assumed implemented).")
        st.markdown(f"- {s['rule']}")
        ev = pd.Series(s["evidence_used"]).rename("value").reset_index().rename(columns={"index": "evidence"})
        ev["value"] = ev["value"].astype(str)
        st.dataframe(ev, hide_index=True, width="stretch")
