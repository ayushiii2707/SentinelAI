"""Ethics Scorecard page: AI Ethics Assessment."""
import altair as alt
import streamlit as st

from dashboard import components as ui
from dashboard.components import C, J


DIM_QUESTION = {
    "Fairness": "Does the system protect every part of the network equally, now and over time?",
    "Transparency": "Can people see how the system works and what it was built from?",
    "Accountability": "Is there a named person responsible, and a record of every evaluation?",
    "Privacy": "Is personal data kept out of, and protected in, the system?",
    "Security": "Can attackers fool the system or the people who run it?",
    "Human Oversight": "Do humans stay genuinely in control of decisions?",
    "Explainability": "Can every decision be explained in terms an analyst understands?",
    "Reliability": "Does the system keep working correctly, including on rare critical alerts and new traffic?",
    "Safety": "Could the system cause harm — for example by missing a real attack?",
}


def render():
    s = J("ethics_scorecard", "summary")
    dims, checks = C("ethics_scorecard", "ethics_dimensions"), C("ethics_scorecard", "ethics_checks")
    ui.page_header("Security & Governance", "Ethics Scorecard",
                   "Every ethics criterion — fairness, transparency, accountability, privacy, security, human oversight, "
                   "explainability, reliability and safety — graded PASS / PARTIAL / FAIL from evidence the other audit "
                   "layers measured on the live system.")
    ui.card_row([
        {"label": "Ethics Dimensions", "value": s["dimensions"], "caption": f"{s['checks']} evidence-based checks"},
        {"label": "High-Risk Ethics Issues", "value": len(s["high_risk_issues"]),
         "caption": "Checks graded FAIL"},
        {"label": "Human Oversight Status", "value": s["human_oversight_status"], "status": s["human_oversight_status"]},
        {"label": "Transparency Status", "value": s["transparency_status"], "status": s["transparency_status"]},
        {"label": "Accountability Status", "value": s["accountability_status"], "status": s["accountability_status"]},
    ])
    oc = s["outcome_counts"]
    ui.insight(title="ⓘ  What this page and its cards mean", bullets=[
        "<b>The idea:</b> ethical principles like 'fairness' or 'accountability' are usually judged by opinion. Here each "
        f"principle is broken into concrete yes/no checks ({s['checks']} in total) and each check is graded from real "
        "evidence produced by the other pages — PASS (fully met), PARTIAL (partly met) or FAIL (not met).",
        f"<b>Ethics Dimensions {s['dimensions']}</b> — the nine principles checked (cards below).",
        f"<b>High-Risk Ethics Issues {len(s['high_risk_issues'])}</b> — checks that failed: "
        + "; ".join(s["high_risk_issues"]) + ".",
        "<b>Human Oversight / Transparency / Accountability Status</b> — the three principles most tied to responsible "
        "deployment, shown up front. A principle is 'Satisfied' only if all its checks pass.",
        f"<b>Overall:</b> {oc.get('PASS', 0)} pass, {oc.get('PARTIAL', 0)} partial, {oc.get('FAIL', 0)} fail. We "
        "deliberately don't average these into one 'ethics score' — many passes must not hide a few serious failures.",
    ])

    st.markdown("#### Ethics dimensions")
    for i in range(0, len(dims), 3):
        cols = st.columns(3)
        for col, (_, d) in zip(cols, dims.iloc[i:i + 3].iterrows()):
            with col:
                st.markdown(
                    f'<div class="sa-card" style="min-height:190px"><div class="lbl">{ui.esc(d["category"])}</div>'
                    f'<div style="margin:6px 0">{ui.badge(d["status"])} &nbsp;{ui.badge(d["risk_level"], "Risk: " + d["risk_level"])}</div>'
                    f'<div class="cap" style="color:{ui.INK};margin-bottom:4px"><i>{ui.esc(DIM_QUESTION.get(d["category"], ""))}</i></div>'
                    f'<div class="cap"><b>Evidence:</b> {ui.esc(d["key_evidence"])}</div>'
                    f'<div class="cap" style="margin-top:4px"><b>Mitigation:</b> {ui.esc(d["mitigation"])}</div>'
                    f'<div class="cap" style="margin-top:4px">{d["passed"]} pass · {d["partial"]} partial · {d["failed"]} fail</div></div>',
                    unsafe_allow_html=True)
                st.write("")

    left, right = st.columns([1.5, 1])
    outcome_colors = {"PASS": ui.STATUS["good"], "PARTIAL": ui.STATUS["warning"], "FAIL": ui.STATUS["critical"]}
    with left:
        st.markdown("#### Ethics category comparison")
        agg = checks.groupby(["category", "outcome"]).size().reset_index(name="checks")
        c = alt.Chart(agg).mark_bar(stroke=ui.SURFACE, strokeWidth=2).encode(
            y=alt.Y("category:N", sort=dims["category"].tolist(), title=None),
            x=alt.X("checks:Q", title="Number of checks"),
            color=alt.Color("outcome:N", scale=ui.scale_for(outcome_colors), title="Outcome"),
            order=alt.Order("outcome:N", sort="descending"),
            tooltip=["category", "outcome", "checks"])
        ui.chart(c, 320)
        ui.insight(
            shows="For each principle, how many of its checks passed (green), partly passed (amber) or failed (red).",
            read="A bar with any red means that principle has at least one serious gap.",
            result="Transparency, accountability and explainability are fully green. Fairness, security and reliability "
                   "each have a red segment — all three failures are about what happens when traffic changes.")
    with right:
        st.markdown("#### Risk distribution")
        rd = dims["risk_level"].value_counts().reindex(["Low", "Medium", "High"], fill_value=0).reset_index()
        rd.columns = ["risk_level", "dimensions"]
        c = alt.Chart(rd).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("risk_level:N", sort=["Low", "Medium", "High"], title="Dimension risk level"),
            y=alt.Y("dimensions:Q", title="Dimensions"),
            color=alt.Color("risk_level:N", scale=ui.scale_for({"Low": ui.STATUS["good"], "Medium": ui.STATUS["warning"],
                                                               "High": ui.STATUS["critical"]}), legend=None),
            tooltip=["risk_level", "dimensions"])
        text = alt.Chart(rd).mark_text(dy=-8, color=ui.INK2).encode(
            x=alt.X("risk_level:N", sort=["Low", "Medium", "High"]), y="dimensions:Q", text="dimensions:Q")
        ui.chart(c + text, 320)
        ui.insight(
            shows="How many of the nine principles fall into each risk level.",
            read="High = at least one check failed; Medium = at least one partial; Low = everything passed.",
            result="An even three-way split: the system is strong on openness, has partial gaps in privacy, oversight and "
                   "safety, and genuine problems in fairness, security and reliability over time.")

    st.markdown("#### All checks")
    st.caption("Every one of the checks: which principle it belongs to, what it asks (criterion), the grade, the exact "
               "evidence behind the grade, and the recommended fix.")
    st.dataframe(checks[["check_id", "category", "criterion", "outcome", "evidence", "mitigation"]],
                 hide_index=True, width="stretch")

    with st.expander("Methodology"):
        m = s["methodology"]
        st.markdown(f"**Approach.** {m['approach']}")
        st.markdown(f"**Outcome points.** PASS = 2, PARTIAL = 1, FAIL = 0. **Category risk rule:** {m['category_risk_rule']}.")
        st.markdown("**Evidence coverage** = points ÷ (2 × checks) per category. It describes how many checks passed "
                    "and is not a measure of how 'ethical' the system is.")
        st.markdown(f"**Why no single score.** {m['no_single_score']}")
        st.markdown("**Frameworks.** " + "; ".join(m["frameworks"]))
