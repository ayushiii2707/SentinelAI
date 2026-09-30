"""Command Center: one-screen status of the whole SentinelAI system and its audit layers."""
import altair as alt
import pandas as pd
import streamlit as st

import config
from core import result_store
from dashboard import components as ui
from dashboard.components import C, J

PIPELINE = [("Cybersecurity Alerts", "NSL-KDD records"), ("Preprocessing", "impute · log1p · one-hot"),
            ("AI Prioritization", "logistic regression"), ("Risk / Priority", "LOW → CRITICAL"),
            ("Fairness + Explainability", "Fairlearn · SHAP"), ("Human Analyst Review", "final decision"),
            ("Governance Monitoring", "impact assessment"), ("Continuous Drift Monitoring", "KS · PSI · triggers")]


def _results():
    return {k: J(k, "summary") for k in ["data_integrity", "threat_surface", "procurement_audit", "risk_impact",
                                         "ethics_scorecard", "drift_monitor"]} | {
        "fairness_xai": J("fairness_xai", "fairness_metrics")}


def layer_headlines(r: dict) -> dict:
    """One measured headline per audit layer, used by the layer cards and the audit chain."""
    e2, e3, e4, e5, e6, e1, e7 = (r[k] for k in ["data_integrity", "threat_surface", "procurement_audit",
                                                 "fairness_xai", "risk_impact", "ethics_scorecard", "drift_monitor"])
    return {
        "data_integrity": f"{e2['indicators_flagged']}/{e2['indicators_total']} bias indicators flagged; CRITICAL incidents "
                          f"are {e2['critical_share_pct']:.2f}% of data ({e2['imbalance_ratio']:.0f}× imbalance).",
        "fairness_xai": f"Selection accuracy {e5['overall_selection']['accuracy']:.3f}; EOD "
                        f"{e5['fairness']['equalized_odds_difference']:.3f}; top driver '{e5['top_global_features'][0]}'.",
        "ethics_scorecard": f"{e1['outcome_counts'].get('FAIL', 0)} failed and {e1['outcome_counts'].get('PARTIAL', 0)} partial "
                            f"of {e1['checks']} evidence checks; human oversight {e1['human_oversight_status'].lower()}.",
        "threat_surface": f"{e3['high_risk_scenarios']}/{e3['scenarios_evaluated']} attack scenarios High/Critical; later R2L "
                          f"intrusions ranked CRITICAL only {e3['r2l_critical_later_pct']:.0f}% of the time.",
        "procurement_audit": f"{e4['mode_label']}: {e4['cost_bias_indicator']['verdict'].lower()}.",
        "risk_impact": f"Overall governance risk {e6['overall_governance_risk']} ({e6['critical_risks']} Critical, "
                       f"{e6['high_risks']} High of {e6['total_risks']}).",
        "drift_monitor": f"{e7['n_flagged']}/{e7['n_windows']} deployment windows flagged; accuracy "
                         f"{e7['baseline']['accuracy']:.3f} → {e7['current_accuracy']:.3f}.",
    }


LAYER_STATUS = {
    "data_integrity": lambda r: "Moderate" if r["data_integrity"]["indicators_flagged"] else "Low",
    "fairness_xai": lambda r: r["fairness_xai"]["fairness_status"],
    "drift_monitor": lambda r: r["drift_monitor"]["current_status"],
    "threat_surface": lambda r: "High" if r["threat_surface"]["residual_high_or_critical"] else "Low",
    "procurement_audit": lambda r: "MONITOR" if not r["procurement_audit"]["is_real_llm"] else (
        "Critical" if r["procurement_audit"]["cost_bias_indicator"]["verdict"].startswith("EVIDENCE") else "Low"),
    "risk_impact": lambda r: r["risk_impact"]["overall_governance_risk"],
    "ethics_scorecard": lambda r: "Not satisfied" if r["ethics_scorecard"]["high_risk_dimensions"] else "Satisfied",
}


def audit_chain():
    """How the audit layers connect: each stage feeds the next, annotated with a measured finding."""
    r = _results()
    h = layer_headlines(r)
    stages = [("Data", "data_integrity"), ("Model", "fairness_xai"), ("Decision", "ethics_scorecard"),
              ("Security", "threat_surface"), ("Recommendations", "procurement_audit"), ("Governance", "risk_impact"),
              ("Deployment", "drift_monitor")]
    out = ['<div class="sa-chain">']
    for stage, key in stages:
        out.append(f'<div class="stage">{stage}</div><div class="exp"><b>{ui.esc(config.MODULES[key]["name"])}</b>'
                   f' — {ui.esc(config.MODULES[key]["tagline"])}<br>{ui.esc(h[key])}</div><div class="down">↓</div>')
    e7 = r["drift_monitor"]
    col = ui.status_color(e7["current_status"])
    out.append(f'<div class="stage">Human Review</div><div class="exp" style="border-left-color:{col}">'
               f'{ui.badge(e7["current_status"])}<br>{ui.esc(e7["governance_action"])}</div></div>')
    st.markdown("".join(out), unsafe_allow_html=True)


def render():
    info = J("pipeline", "system_info")
    r = _results()
    e5, e6, e7 = r["fairness_xai"], r["risk_impact"], r["drift_monitor"]
    rep = J("final_audit", "audit_report")
    sel = e5["overall_selection"]
    dep = rep["16_deployment_recommendation"]

    st.markdown(
        f'<div class="sa-hero-top"><div class="brand">SENTINELAI · COMMAND CENTER</div>'
        f'<div class="headline">AI-ranked incident triage, continuously audited.</div>'
        f'<div class="sub">SentinelAI ranks every security alert from LOW to CRITICAL so analysts investigate the '
        f'right incidents first — and audits itself for bias, explainability, security, governance and drift. '
        f'Humans make every final decision.</div>'
        f'<div style="margin-top:.9rem">{ui.badge(e7["current_status"], "Operation: " + e7["current_status"])} '
        f'&nbsp;{ui.badge(e6["overall_governance_risk"], "Governance risk: " + e6["overall_governance_risk"])} '
        f'&nbsp;{ui.badge(e5["fairness_status"], "Fairness at deployment: " + e5["fairness_status"])}</div></div>',
        unsafe_allow_html=True)

    ui.card_row([
        {"label": "Total Incidents", "value": f"{info['total_incidents']:,}",
         "caption": f"+{info['novel_rows']:,} later-traffic records used for drift"},
        {"label": "Model Accuracy", "value": ui.pct(sel["accuracy"], 2),
         "caption": "Selecting HIGH/CRITICAL incidents correctly (held-out)"},
        {"label": "F1 Score", "value": ui.num(sel["f1"]), "caption": "Balance of precision and recall"},
        {"label": "Fairness Status", "value": e5["fairness_status"], "status": e5["fairness_status"],
         "caption": f"At deployment · EOD {e5['fairness']['equalized_odds_difference']:.3f}"},

        {"label": "Drift Status", "value": e7["current_status"], "status": e7["current_status"],
         "caption": f"Latest simulated deployment window ({e7['current_window']})"},
        {"label": "Human Review Windows", "value": f"{e7['n_flagged']} / {e7['n_windows']}",
         "caption": f"First flagged at window {e7['first_flagged_window']}", "accent": ui.STATUS["critical"]},
        {"label": "Governance Risk", "value": e6["overall_governance_risk"], "status": e6["overall_governance_risk"],
         "caption": "Highest inherent severity in the impact assessment"},
        {"label": "Deployment", "value": "Human-in-the-loop", "small": True,
         "caption": dep["status"].split("—")[0].strip().title() + " · AI recommends, analyst decides"},
    ])
    ui.insight(title="ⓘ  What these cards mean", bullets=[
        f"<b>Total Incidents</b> — how many security alerts the system was built and tested on (plus "
        f"{info['novel_rows']:,} newer alerts used to see how it copes with change).",
        f"<b>Model Accuracy</b> — out of every 100 unseen alerts, about {sel['accuracy'] * 100:.1f} get the right "
        "'investigate now / can wait' decision.",
        "<b>F1 Score</b> — one number combining 'few false alarms' and 'few missed attacks'; 1.0 would be perfect.",
        "<b>Fairness Status</b> — whether mistakes are spread evenly across tcp, udp and icmp traffic. ACCEPTABLE means "
        "no part of the network is protected worse than another at launch.",
        "<b>Drift Status</b> — whether the model is still reliable after the traffic changes. HUMAN REVIEW REQUIRED means "
        "its accuracy or fairness has slipped too far to be trusted without a person checking.",
        f"<b>Human Review Windows</b> — the system was tested over {e7['n_windows']} simulated time periods; this counts "
        "how many of them set off the alarm.",
        "<b>Governance Risk</b> — the most serious risk found in the impact assessment (Low → Moderate → High → Critical).",
        "<b>Deployment</b> — how the system is allowed to be used: the AI only recommends; a human makes every decision.",
    ])

    st.markdown("#### System pipeline")
    nodes = []
    for i, (name, sub) in enumerate(PIPELINE):
        hl = " hl" if name in ("AI Prioritization", "Human Analyst Review") else ""
        nodes.append(f'<div class="sa-node{hl}">{name}<span class="sub">{sub}</span></div>')
        if i < len(PIPELINE) - 1:
            nodes.append('<span class="sa-arrow">→</span>')
    st.markdown(f'<div class="sa-panel"><div class="sa-flow">{"".join(nodes)}</div></div>', unsafe_allow_html=True)
    ui.insight(
        shows="The journey of every alert through SentinelAI, left to right.",
        read="Raw alerts are cleaned (Preprocessing), scored by the model (AI Prioritization), given a LOW–CRITICAL "
             "label, checked for fairness and explained, then a <b>human analyst makes the decision</b>. Governance and "
             "drift monitoring watch the whole system continuously. The two highlighted boxes are the AI step and the "
             "human step — the AI recommends, the human decides.")

    st.markdown("#### Priority distribution")
    preds = C("pipeline", "test_predictions")
    dist = pd.concat([
        preds["pred_priority"].value_counts().rename_axis("tier").reset_index(name="count").assign(source="Predicted"),
        preds["true_priority"].value_counts().rename_axis("tier").reset_index(name="count").assign(source="Actual"),
    ])
    base = alt.Chart(dist).encode(
        x=alt.X("tier:N", sort=config.PRIORITY_ORDER, title="Priority tier",
                axis=alt.Axis(labelAngle=0, labelFontSize=12)),
        xOffset=alt.XOffset("source:N", sort=["Predicted", "Actual"]),
        y=alt.Y("count:Q", title="Incidents (square-root scale)", scale=alt.Scale(type="sqrt")))
    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        color=alt.Color("source:N", scale=alt.Scale(domain=["Predicted", "Actual"], range=[ui.ACCENT, ui.AXIS]),
                        title=None),
        tooltip=["tier", "source", alt.Tooltip("count:Q", format=",")])
    labels = base.mark_text(dy=-8, fontSize=11, color=ui.INK2).encode(text=alt.Text("count:Q", format=","))
    ui.chart(bars + labels, 320, f"Model predictions (blue) vs ground truth (grey) on {len(preds):,} held-out incidents. "
                                 "Square-root scale so the rare CRITICAL tier is still visible.")
    tc = preds["true_priority"].value_counts()
    pc = preds["pred_priority"].value_counts()
    ui.insight(
        shows="How many of the 37,792 test alerts the model placed in each priority (blue), next to how many really "
              "belong there (grey).",
        read="If blue and grey bars are the same height, the model reproduces the real mix. The scale is squashed "
             "(square-root) so the tiny CRITICAL bars are still visible.",
        result=f"LOW, MEDIUM and HIGH match almost exactly. But the model labels only <b>{pc.get('CRITICAL', 0)}</b> alerts "
               f"CRITICAL when <b>{tc.get('CRITICAL', 0)}</b> really are — it under-calls the rarest, most dangerous "
               "attacks, which is why analysts can't ignore the lower tiers.")

    st.markdown("#### Audit layers")
    h = layer_headlines(r)
    cells = []
    for key, meta in config.MODULES.items():
        s = result_store.status(key)
        stat = LAYER_STATUS[key](r) if s["status"] == "COMPLETE" else "NOT RUN"
        cells.append(f'<div class="sa-card" style="--accent:{ui.status_color(stat)}"><div class="lbl">'
                     f'{ui.esc(meta["name"])}</div><div class="val small">{ui.badge(stat)}</div>'
                     f'<div class="cap">{ui.esc(h[key])}</div></div>')
    st.markdown(f'<div class="sa-grid">{"".join(cells)}</div>', unsafe_allow_html=True)
    ui.insight(
        shows="One card per audit layer — each is a separate check on the system, with its own status and headline finding.",
        read="Badge colour and icon give the verdict (✓ green = fine, ▲ amber = watch, ◆ orange = high, ■ red = critical). "
             "Open the matching page in the sidebar for the details behind each one.",
        result="The data has warning signs, the model is fair at launch, but drift, security threats and governance risk "
               "all say a human must stay in control.")
    st.write("")

    st.markdown("#### Audit chain")
    st.caption("Each layer consumes the previous layer's evidence — together they answer whether the system stays fair, "
               "explainable, secure, ethical and reliable as its environment changes.")
    audit_chain()
