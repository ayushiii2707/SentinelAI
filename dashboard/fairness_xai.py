"""Fairness & XAI page: Fairness & Explainability Audit."""
import altair as alt
import pandas as pd
import streamlit as st

import config
from dashboard import components as ui
from dashboard.components import C, J
from dashboard.incident_queue import explain_incident

METRIC_HELP = {
    "Demographic Parity Difference": "Difference in selection rates between groups. Closer to 0 = smaller "
                                     "selection-rate disparity. Not required to be 0 when true attack rates differ.",
    "Equalized Odds Difference": "Largest gap between groups in true-positive or false-positive rate. Closer to 0 = "
                                 "errors are shared more equally.",
    "Perfect-model DPD": "DPD a model with zero errors would have, purely because groups have different base rates.",
}


def render():
    m = J("fairness_xai", "fairness_metrics")
    groups, cms = C("fairness_xai", "group_metrics"), C("fairness_xai", "confusion_matrices")
    o, f = m["overall_selection"], m["fairness"]
    ui.page_header("Model Assurance", "Fairness & Explainability",
                   "Is the ranking fair across network segments, and can every decision be explained? Fairlearn "
                   "MetricFrame on the decision 'select for immediate "
                   f"investigation' (predicted HIGH or CRITICAL), grouped by {config.AUDIT_GROUP_COLUMN}; SHAP explains "
                   "every ranking.")
    st.caption(m["audit_group_note"])
    ui.card_row([
        {"label": "Accuracy", "value": ui.num(o["accuracy"]), "caption": "Share of correct select / not-select decisions"},
        {"label": "Precision", "value": ui.num(o["precision"]), "caption": "Selected incidents that truly were urgent"},
        {"label": "Recall", "value": ui.num(o["recall"]), "caption": "Urgent incidents that were selected"},
        {"label": "F1", "value": ui.num(o["f1"]), "caption": "Harmonic mean of precision & recall"},
    ])
    ui.insight(title="ⓘ  What these cards mean", bullets=[
        "All four judge one decision: <b>should this alert be investigated now?</b> (the model says yes when it predicts "
        f"HIGH or CRITICAL). Tested on {int(o['count']):,} alerts the model never saw while learning.",
        f"<b>Accuracy {o['accuracy']:.3f}</b> — {o['accuracy'] * 100:.1f} of every 100 decisions are right.",
        f"<b>Precision {o['precision']:.3f}</b> — when the model raises the alarm it is right {o['precision'] * 100:.1f}% of "
        "the time, so analysts waste little time on false alarms.",
        f"<b>Recall {o['recall']:.3f}</b> — it catches {o['recall'] * 100:.1f}% of the alerts that really are urgent; the "
        f"other {(1 - o['recall']) * 100:.1f}% are missed. For security, missed attacks are the dangerous error.",
        "<b>F1</b> — precision and recall combined into one score; 1.0 = no false alarms and no misses.",
    ])
    ui.card_row([
        {"label": "DPD", "value": ui.num(f["demographic_parity_difference"]), "caption": METRIC_HELP["Demographic Parity Difference"]},
        {"label": "EOD", "value": ui.num(f["equalized_odds_difference"]), "caption": METRIC_HELP["Equalized Odds Difference"]},
        {"label": "Largest Group Accuracy Gap", "value": ui.num(f["largest_group_accuracy_gap"]), "caption": "Best vs worst group accuracy"},
        {"label": "Fairness Status", "value": m["fairness_status"], "status": m["fairness_status"],
         "caption": f"Tier accuracy {m['tier']['accuracy']:.3f} · macro F1 {m['tier']['macro_f1']:.3f}"},
    ])
    gm = groups.set_index("group")
    ui.insight(title="ⓘ  What these fairness numbers mean", bullets=[
        f"<b>DPD {f['demographic_parity_difference']:.3f}</b> (Demographic Parity Difference) — the biggest gap in how "
        f"<i>often</i> each protocol's alerts get flagged. TCP alerts are flagged {gm.loc['tcp','selection_rate']:.0%} of the "
        f"time and UDP only {gm.loc['udp','selection_rate']:.0%}. That sounds unfair — but it matches reality: "
        f"{gm.loc['tcp','true_base_rate']:.0%} of TCP alerts and only {gm.loc['udp','true_base_rate']:.0%} of UDP alerts are "
        "truly urgent. A perfect model would have the same gap.",
        f"<b>EOD {f['equalized_odds_difference']:.3f}</b> (Equalized Odds Difference) — the biggest gap in how often the "
        "model makes <i>mistakes</i> (misses or false alarms) on each protocol. This is the fairness test that matters "
        "here: close to 0 means every part of the network is protected equally well.",
        f"<b>Largest Group Accuracy Gap {f['largest_group_accuracy_gap']:.3f}</b> — the best-served protocol is only "
        f"{f['largest_group_accuracy_gap'] * 100:.1f} points more accurate than the worst.",
        f"<b>Fairness Status {m['fairness_status']}</b> — our rule: fair if EOD ≤ 0.10. " + m["fairness_status_note"],
    ])

    a, b = st.columns(2)
    with a:
        st.markdown("#### Confusion matrix")
        kind = st.radio("Matrix", ["priority_tier", "selection"], horizontal=True, key="e5_cm",
                        format_func=lambda k: "4 priority tiers" if k == "priority_tier" else "Selected vs not")
        cm = cms[cms["matrix"] == kind]
        order = config.PRIORITY_ORDER if kind == "priority_tier" else ["Not selected", "Selected"]
        base = alt.Chart(cm).encode(x=alt.X("predicted:N", sort=order, title="Predicted"),
                                    y=alt.Y("actual:N", sort=order, title="Actual"))
        heat = base.mark_rect(stroke=ui.SURFACE, strokeWidth=2).encode(
            color=alt.Color("log_count:Q", scale=alt.Scale(range=[ui.RAISED, "#86b6ef"]), legend=None),
            tooltip=["actual", "predicted", alt.Tooltip("count:Q", format=",")]
        ).transform_calculate(log_count="log(datum.count + 1)")
        text = base.mark_text(fontSize=12).encode(
            text=alt.Text("count:Q", format=","),
            color=alt.condition("datum.count > 2000", alt.value(ui.PAGE), alt.value(ui.INK)))
        ui.chart(heat + text, 300)
        cmx = cm.set_index(["actual", "predicted"])["count"]
        if kind == "priority_tier":
            ui.insight(
                shows="Every test alert, sorted by its real priority (rows) and the priority the model gave it (columns).",
                read="The diagonal from top-left to bottom-right holds the correct answers; every other cell is a mistake. "
                     "Brighter = more alerts (the colour is compressed so small mistake counts still show).",
                result=f"Almost everything is on the diagonal. The most important mistake is the <b>{cmx[('CRITICAL','LOW')]} "
                       "CRITICAL break-ins labelled LOW</b> — real intrusions the model would let wait in the queue.")
        else:
            ui.insight(
                shows="The same alerts reduced to the yes/no decision 'investigate now?'.",
                read="Top-left = harmless and left alone (correct); bottom-right = urgent and flagged (correct); "
                     "top-right = false alarms; bottom-left = missed urgent alerts.",
                result=f"{cmx[('Not selected','Selected')]} false alarms and <b>{cmx[('Selected','Not selected')]} missed urgent "
                       f"alerts</b> out of {int(cm['count'].sum()):,}.")
    with b:
        st.markdown("#### Fairness metrics")
        fm = pd.DataFrame({"metric": ["Demographic Parity Difference", "Perfect-model DPD", "Equalized Odds Difference"],
                           "value": [f["demographic_parity_difference"], m["label_base_rate_dpd"], f["equalized_odds_difference"]]})
        c = alt.Chart(fm).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, color=ui.SERIES[0]).encode(
            y=alt.Y("metric:N", sort=None, title=None), x=alt.X("value:Q", title="Value (0 = no gap)"),
            tooltip=["metric", alt.Tooltip("value:Q", format=".4f")])
        t = alt.Chart(fm).mark_text(align="left", dx=4, color=ui.INK2).encode(
            y=alt.Y("metric:N", sort=None), x="value:Q", text=alt.Text("value:Q", format=".3f"))
        ui.chart(c + t, 200)
        ui.insight(
            shows="The two fairness measures, plus a reference bar: the DPD a model with zero mistakes would get.",
            read="0 = no gap between protocols. Compare the first two bars: if they are equal, the whole selection-rate "
                 "gap comes from real differences in the traffic, not from the model.",
            result=f"DPD {f['demographic_parity_difference']:.3f} vs perfect-model {m['label_base_rate_dpd']:.3f} — the model "
                   f"adds no bias of its own, and the error gap (EOD) is a tiny {f['equalized_odds_difference']:.3f}.")

    a, b = st.columns(2)
    with a:
        st.markdown("#### Selection rate by group")
        sr = groups.melt(id_vars="group", value_vars=["selection_rate", "true_base_rate"], var_name="series", value_name="rate")
        sr["series"] = sr["series"].map({"selection_rate": "Model selection rate", "true_base_rate": "True urgent rate"})
        c = alt.Chart(sr).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("group:N", title="Audit group"), xOffset="series:N",
            y=alt.Y("rate:Q", title="Rate", axis=alt.Axis(format="%")),
            color=alt.Color("series:N", scale=alt.Scale(range=[ui.SERIES[0], ui.AXIS]), title=None),
            tooltip=["group", "series", alt.Tooltip("rate:Q", format=".3f")])
        ui.chart(c, 260)
        ui.insight(
            shows="For each protocol: how often the model flags its alerts (blue) vs how often they truly are urgent (grey).",
            read="Matching bars = the model flags each protocol exactly as often as it should — no over- or "
                 "under-policing of any part of the network.",
            result="Blue and grey match for all three protocols.")
    with b:
        st.markdown("#### Accuracy by group")
        c = alt.Chart(groups).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("group:N", title="Audit group"), y=alt.Y("accuracy:Q", title="Selection accuracy", scale=alt.Scale(domain=[0.9, 1])),
            color=alt.Color("group:N", scale=ui.scale_for(ui.GROUP_COLORS), legend=None),
            tooltip=["group", alt.Tooltip("accuracy:Q", format=".4f"), alt.Tooltip("count:Q", format=",")])
        t = alt.Chart(groups).mark_text(dy=-8, color=ui.INK2).encode(x="group:N", y="accuracy:Q", text=alt.Text("accuracy:Q", format=".3f"))
        ui.chart(c + t, 260)
        ui.insight(
            shows="The share of correct 'investigate now?' decisions within each protocol.",
            read="The axis starts at 90% so small differences are visible — all three bars are actually very high.",
            result=f"ICMP {gm.loc['icmp','accuracy']:.1%}, TCP {gm.loc['tcp','accuracy']:.1%}, UDP {gm.loc['udp','accuracy']:.1%} "
                   "— every protocol is served almost equally well at launch.")
    st.dataframe(groups.round(4), hide_index=True, width="stretch")
    st.caption("Full per-protocol table. true_positive_rate = share of urgent alerts caught; false_positive_rate = share "
               "of harmless alerts wrongly flagged; false_negative_rate = share of urgent alerts missed; true_base_rate = "
               "share of alerts that really are urgent.")

    st.markdown("#### SHAP feature importance")
    gi = C("fairness_xai", "shap_global_importance")
    tier = st.selectbox("Explained tier", gi["tier"].unique().tolist()[::-1], key="e5_tier")
    top = gi[gi["tier"] == tier].nsmallest(12, "rank")
    c = alt.Chart(top).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, color=ui.SERIES[0]).encode(
        y=alt.Y("feature:N", sort="-x", title=None), x=alt.X("mean_abs_shap:Q", title="Mean |SHAP| (log-odds)"),
        tooltip=["feature", alt.Tooltip("mean_abs_shap:Q", format=".4f")])
    ui.chart(c, 320)
    from core.glossary import FEATURE_INFO
    top3 = top.head(3)["feature"].tolist()
    ui.insight(
        shows=f"Which of the 41 recorded measurements the model relies on most when deciding "
              f"{'on any priority' if tier.startswith('ALL') else 'whether an alert is ' + tier} (averaged over 2,000 alerts).",
        read="Longer bar = that measurement has more influence on the model's decisions. Use the drop-down to see the "
             "reasons for each priority separately.",
        result="Top three: " + "; ".join(f"<b>{x}</b> ({FEATURE_INFO.get(x, '').lower()})" for x in top3)
               + ". These are sensible security signals — how the connection ended, bursts of connections, how much data "
                 "moved — so the model's reasoning makes sense to an analyst.")

    st.markdown("#### Explain an incident")
    st.caption("Per-incident explanations (top positive and negative contributors) — the same view analysts get in the "
               "Incident Queue.")
    inc, local = C("fairness_xai", "shap_incidents"), C("fairness_xai", "shap_local_explanations")
    fcol, icol = st.columns([1, 2])
    with fcol:
        tier_f = st.selectbox("Filter by predicted priority", ["All"] + config.PRIORITY_ORDER, key="e5_filter")
    pool = inc if tier_f == "All" else inc[inc["pred_priority"] == tier_f]
    with icol:
        iid = st.selectbox("Incident ID", pool["incident_id"].tolist(), key="e5_incident")
    explain_incident(inc, local, iid)

    with st.expander("Methodology"):
        x = m["explainability"]
        st.markdown(f"- Explainer: {x['explainer']}; output space: {x['output_space']}; background {x['background_size']} "
                    f"training incidents; SHAP {x['shap_version']}.")
        st.markdown(f"- Additivity check (base + ΣSHAP = model logit): max error {x['additivity_max_error']:.1e}.")
        st.markdown(f"- {x['explained_incidents']} incidents with stored local explanations (stratified by true tier).")
        st.markdown("- SentinelAI deploys an interpretable logistic regression, so the exact LinearExplainer is used "
                    "(TreeExplainer would apply to the Random Forest comparator).")
