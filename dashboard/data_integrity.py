"""Data Integrity page: is the data the model learns from representative and trustworthy?"""
import altair as alt
import streamlit as st

import config
from dashboard import components as ui
from dashboard.components import C, J

TIER_ORDER = "indexof(['LOW','MEDIUM','HIGH','CRITICAL'], datum.tier)"


def render():
    s = J("data_integrity", "summary")
    cls, groups = C("data_integrity", "class_distribution"), C("data_integrity", "group_distribution")
    ind = C("data_integrity", "indicators")
    gt = C("data_integrity", "group_tier_distribution")
    cmp_ = C("data_integrity", "mitigation_comparison").set_index("variant")
    ov = s["overview"]
    c_pct = cls.set_index("tier")["pct"]
    g_pct = groups.set_index("group")["pct"]
    ui.page_header("Model Assurance", "Data Integrity",
                   "A model can only be as good as the data it learns from. This page checks whether SentinelAI's "
                   "training data is complete, balanced, consistent and still representative of today's attacks.")
    st.info("Bias does not automatically imply unfairness; this audit identifies potential sources of bias that "
            "require further evaluation.")

    ui.card_row([
        {"label": "Dataset Size", "value": f"{ov['rows']:,}", "caption": f"{ov['features']} features · {ov['duplicate_rows']:,} duplicate rows"},
        {"label": "Class Imbalance", "value": f"{s['imbalance_ratio']:.0f}×", "caption": f"Largest tier vs CRITICAL ({s['critical_share_pct']:.2f}% of rows)"},
        {"label": "Missing Data", "value": f"{ov['total_missing_cells']:,} cells", "caption": "Across all 41 features"},
        {"label": "Group Representation", "value": f"{s['smallest_group_pct']:.1f}%", "caption": f"Smallest audit group: '{s['smallest_group']}'"},
        {"label": "Bias Indicators", "value": f"{s['indicators_flagged']} / {s['indicators_total']}", "caption": "Flagged by documented rules"},
        {"label": "Mitigation Status", "value": s["mitigation"]["status"], "small": True,
         "caption": f"Best: {s['mitigation']['best_critical_recall_variant'].replace('_', ' ')}"},
    ])
    ui.insight(title="ⓘ  What these cards mean", bullets=[
        f"<b>Dataset Size — {ov['rows']:,}.</b> Each row is one network connection treated as a security alert, "
        f"described by {ov['features']} measurements. No row appears twice, so the model can't score well by memorising copies.",
        f"<b>Class Imbalance — {s['imbalance_ratio']:.0f}×.</b> For every CRITICAL alert there are about "
        f"{s['imbalance_ratio']:.0f} LOW ones. CRITICAL alerts are only {s['critical_share_pct']:.2f}% of the data. "
        "Why it matters: a model could almost ignore critical attacks and still look 99% accurate, so accuracy alone "
        "can hide the most dangerous mistakes.",
        f"<b>Missing Data — {ov['total_missing_cells']:,}.</b> Every field of every record is filled in, so no values "
        "had to be guessed.",
        f"<b>Group Representation — {s['smallest_group_pct']:.1f}%.</b> Alerts are grouped by network protocol "
        f"(tcp, udp, icmp). The smallest group, {s['smallest_group']}, has only {s['smallest_group_pct']:.1f}% of the "
        "data, so the model has seen fewer examples of it and results for it are less certain.",
        f"<b>Bias Indicators — {s['indicators_flagged']} of {s['indicators_total']}.</b> Seven written rules check for "
        "known kinds of data bias; each is listed in the table at the bottom of this page.",
        "<b>Mitigation Status.</b> We tested techniques that correct the imbalance, but did not switch them on "
        "automatically, because they trade one kind of error for another (see 'Mitigation comparison').",
    ])

    a, b = st.columns(2)
    with a:
        st.markdown("#### Target distribution")
        c = alt.Chart(cls).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("tier:N", sort=config.PRIORITY_ORDER, title="Priority tier", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("count:Q", title="Incidents"),
            color=alt.Color("tier:N", scale=ui.scale_for(ui.TIER_COLORS), legend=None),
            tooltip=["tier", alt.Tooltip("count:Q", format=","), alt.Tooltip("pct:Q", format=".2f", title="%")])
        t = alt.Chart(cls).mark_text(dy=-8, color=ui.INK2, fontSize=11).encode(
            x=alt.X("tier:N", sort=config.PRIORITY_ORDER), y="count:Q", text=alt.Text("pct:Q", format=".1f"))
        ui.chart(c + t, 280)
        ui.insight(
            shows="How many alerts of each priority the data contains (the 'target' the model learns to predict). "
                  "Numbers on the bars are percentages.",
            read="Tall bar = the model sees lots of examples; tiny bar = it sees very few.",
            result=f"{c_pct['LOW']:.1f}% of alerts are harmless (LOW) and {c_pct['HIGH']:.1f}% are denial-of-service "
                   f"(HIGH), but only <b>{c_pct['CRITICAL']:.2f}%</b> are CRITICAL break-ins. The most dangerous "
                   "alerts are the ones the model has the least experience with — so we must check CRITICAL "
                   "separately instead of trusting overall accuracy.")
    with b:
        st.markdown("#### Group distribution")
        c = alt.Chart(groups).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("group:N", title="Network protocol (audit group)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("count:Q", title="Incidents"),
            color=alt.Color("group:N", scale=ui.scale_for(ui.GROUP_COLORS), legend=None),
            tooltip=["group", alt.Tooltip("count:Q", format=","), alt.Tooltip("pct:Q", format=".2f")])
        t = alt.Chart(groups).mark_text(dy=-8, color=ui.INK2, fontSize=11).encode(
            x="group:N", y="count:Q", text=alt.Text("pct:Q", format=".1f"))
        ui.chart(c + t, 280)
        ui.insight(
            shows="How the alerts split across the three network protocols. We use protocol as the 'group' for "
                  "fairness checks — it is a property of the traffic, not of any person.",
            read="Each bar is one protocol: <b>tcp</b> carries web, email, file transfer and logins; <b>udp</b> carries "
                 "quick messages like DNS lookups; <b>icmp</b> carries network 'pings'.",
            result=f"TCP dominates with {g_pct['tcp']:.1f}%. ICMP is only {g_pct['icmp']:.1f}%, so the model learns "
                   "less about it. Later we check whether each protocol's attacks are caught equally well.")

    a, b = st.columns(2)
    with a:
        st.markdown("#### Priority mix within each group")
        c = alt.Chart(gt).mark_bar(stroke=ui.SURFACE, strokeWidth=2).encode(
            y=alt.Y("group:N", title=None), x=alt.X("pct:Q", title="% of the group's incidents"),
            color=alt.Color("tier:N", scale=ui.scale_for(ui.TIER_COLORS), title="Tier", sort=config.PRIORITY_ORDER),
            order=alt.Order("tier_order:Q"), tooltip=["group", "tier", alt.Tooltip("pct:Q", format=".1f"), "count"]
        ).transform_calculate(tier_order=TIER_ORDER)
        ui.chart(c, 220)
        it = s["independence_test"]
        g = gt.pivot(index="group", columns="tier", values="pct")
        ui.insight(
            shows="For each protocol, what share of its alerts are LOW, MEDIUM, HIGH and CRITICAL.",
            read="Each bar adds up to 100%. If all bars looked the same, protocol would tell you nothing about "
                 "danger; different bars mean each protocol carries a different threat mix.",
            result=f"They are very different: {g.loc['udp','LOW']:.0f}% of UDP alerts are harmless, while "
                   f"{g.loc['icmp','MEDIUM']:.0f}% of ICMP alerts are scans and {g.loc['tcp','HIGH']:.0f}% of TCP alerts are "
                   f"floods. A statistical test confirms the link is real (Cramér's V = {it['cramers_v']:.2f}, where 0 = "
                   "no link and 1 = total). So a correct model <b>must</b> flag some protocols more often than others — "
                   "that is reality, not bias.")
    with b:
        st.markdown("#### Missing values")
        miss = C("data_integrity", "missing")
        c = alt.Chart(miss).mark_bar().encode(
            x=alt.X("feature:N", sort=None, title="Feature", axis=alt.Axis(labels=False, ticks=False)),
            y=alt.Y("missing_pct:Q", title="Missing (%)", scale=alt.Scale(domain=[0, 1])),
            tooltip=["feature", "missing_count", "missing_pct"])
        ui.chart(c, 150)
        ui.insight(
            shows="The percentage of empty values in each of the 41 features (hover to see feature names).",
            read="Any bar above zero would mean some records are incomplete and values had to be filled in by guesswork.",
            result="All bars are at zero — the data is complete. The pipeline still keeps an automatic filler "
                   "(median / most common value) so future, messier real-world logs won't break it."
            if miss["missing_count"].sum() == 0 else
            f"{int(miss['missing_count'].sum())} values are missing and were filled in automatically.")

    st.markdown("#### Feature distribution by group")
    hist = C("data_integrity", "feature_histograms")
    feat = st.selectbox("Feature", hist["feature"].unique().tolist(), key="e2_feat",
                        help="Pick a measurement to compare how it behaves in tcp, udp and icmp traffic.")
    h = hist[hist["feature"] == feat]
    c = alt.Chart(h).mark_line(strokeWidth=2, interpolate="step-after").encode(
        x=alt.X("bin_left:Q", title=f"{feat} ({h['transform'].iloc[0]})"),
        y=alt.Y("fraction:Q", title="Fraction of group", axis=alt.Axis(format="%")),
        color=alt.Color("group:N", scale=ui.scale_for(ui.GROUP_COLORS), title="Group"),
        tooltip=["group", alt.Tooltip("bin_left:Q", format=".2f"), alt.Tooltip("fraction:Q", format=".1%")])
    ui.chart(c, 260)
    from core.glossary import FEATURE_INFO
    ui.insight(
        shows=f"How the values of <b>{feat}</b> ({FEATURE_INFO.get(feat, '').lower()}) are spread within each protocol.",
        read="The x-axis is the value (byte and count features use a log scale because they range from 0 to billions); "
             "the y-axis is the share of that protocol's alerts at that value. Where the lines have different shapes, "
             "the protocols behave differently — and those differences are what the model learns from.",
        result="Try <b>serror_rate</b>: TCP has a big spike at 1.0 — connections that were never completed, the signature "
               "of a SYN-flood attack — which UDP and ICMP don't have. The model uses exactly this kind of pattern.")

    a, b = st.columns(2)
    with a:
        st.markdown("#### Development data vs later collection")
        shift = C("data_integrity", "category_shift").set_index("attack_category")
        cs = shift.reset_index().melt(id_vars="attack_category", var_name="source", value_name="pct")
        cs["source"] = cs["source"].map({"development_pct": "Development (KDDTrain+)", "later_collection_pct": "Later (KDDTest+)"})
        c = alt.Chart(cs).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("attack_category:N", sort=["normal", "Probe", "DoS", "R2L", "U2R"], title="Attack category",
                    axis=alt.Axis(labelAngle=0)),
            xOffset="source:N", y=alt.Y("pct:Q", title="% of records"),
            color=alt.Color("source:N", scale=alt.Scale(range=[ui.SERIES[0], ui.SERIES[1]]), title=None),
            tooltip=["attack_category", "source", alt.Tooltip("pct:Q", format=".2f")])
        ui.chart(c, 260)
        ui.insight(
            shows="The mix of attack types in the data the model learned from (blue) versus traffic collected later (orange).",
            read="normal = no attack · Probe = scanning · DoS = flooding a service · R2L = an outsider breaking in · "
                 "U2R = a user becoming administrator. If blue and orange match, the past is a good guide to the future.",
            result=f"They don't match: break-ins (R2L) rise from {shift.loc['R2L','development_pct']:.1f}% to "
                   f"<b>{shift.loc['R2L','later_collection_pct']:.1f}%</b>, and the later data contains "
                   f"<b>{len(s['novel_only_attacks'])} attack types the model has never seen</b>. The model is prepared for "
                   "yesterday's attacks — the Drift Monitor shows what happens when tomorrow's arrive.")
    with b:
        st.markdown("#### Before / after mitigation")
        eff = C("data_integrity", "mitigation_effective_distribution")
        c = alt.Chart(eff).mark_bar(stroke=ui.SURFACE, strokeWidth=2).encode(
            y=alt.Y("variant:N", title=None, sort=["baseline", "class_weighting", "group_reweighing"]),
            x=alt.X("effective_pct:Q", title="Effective training weight (%)"),
            color=alt.Color("tier:N", scale=ui.scale_for(ui.TIER_COLORS), title="Tier", sort=config.PRIORITY_ORDER),
            order=alt.Order("tier_order:Q"),
            tooltip=["variant", "tier", alt.Tooltip("effective_pct:Q", format=".2f")]
        ).transform_calculate(tier_order=TIER_ORDER)
        ui.chart(c, 260)
        ui.insight(
            shows="How much attention each priority gets while the model is learning, before and after two fixes.",
            read="<b>baseline</b> = learn from the data as it is. <b>class_weighting</b> = count each rare CRITICAL "
                 "example as many times as needed so every priority gets an equal 25% share. <b>group_reweighing</b> = "
                 "adjust weights so no protocol is linked to any priority.",
            result="In the baseline, CRITICAL gets under 1% of the model's attention — class weighting raises that to 25%.")

    st.markdown("#### Mitigation comparison")
    m = cmp_.reset_index().melt(id_vars="variant", value_vars=["tier_accuracy", "critical_recall", "critical_precision",
                                                                "selection_accuracy"], var_name="metric", value_name="value")
    c = alt.Chart(m).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X("metric:N", title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("variant:N", sort=["baseline", "class_weighting", "group_reweighing"]),
        y=alt.Y("value:Q", title="Score (test set)", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("variant:N", scale=alt.Scale(domain=["baseline", "class_weighting", "group_reweighing"],
                                                     range=ui.SERIES[:3]), title="Variant"),
        tooltip=["variant", "metric", alt.Tooltip("value:Q", format=".3f")])
    ui.chart(c, 280)
    bl, cw = cmp_.loc["baseline"], cmp_.loc["class_weighting"]
    ui.insight(
        shows="What each fix actually did to the model, measured on the same 37,792 unseen alerts.",
        read="<b>tier_accuracy</b> = share of alerts given exactly the right priority. <b>critical_recall</b> = share of "
             "real CRITICAL alerts that were caught. <b>critical_precision</b> = share of CRITICAL warnings that were "
             "real (the rest are false alarms). <b>selection_accuracy</b> = share of correct 'investigate now or not' "
             "decisions.",
        result=f"Class weighting catches far more break-ins (critical recall {bl['critical_recall']:.0%} → "
               f"<b>{cw['critical_recall']:.0%}</b>) but now only {cw['critical_precision']:.0%} of its CRITICAL warnings "
               f"are real (was {bl['critical_precision']:.0%}) — about two false alarms for every real one. Fewer missed "
               "attacks vs. more wasted analyst time is a judgement call, so we report it for people to decide rather than "
               "switching it on silently.")
    st.dataframe(cmp_.reset_index().round(4), hide_index=True, width="stretch")

    st.markdown("#### Bias indicators")
    st.dataframe(ind, hide_index=True, width="stretch")
    ui.insight(
        shows="Seven checks for known kinds of data bias, each with its measured value, the rule used, and whether it "
              "was flagged.",
        read="<b>Class imbalance</b> — some priorities are much rarer. <b>Group share</b> — some protocols are "
             "under-represented. <b>Group × priority dependence</b> — protocol and danger level are linked. "
             "<b>Conflicting labels</b> (measurement bias) — identical records with different answers, i.e. labelling "
             "noise. <b>Attack-mix shift</b> and <b>unseen attack types</b> (historical bias) — the data is out of date. "
             "<b>Missing cells</b> — incomplete records.",
        result=f"{s['indicators_flagged']} of {s['indicators_total']} are flagged. These are <i>warning signs</i>, not proof "
               "of unfairness — the Fairness & Explainability page tests whether they actually cause unequal mistakes.")
    with st.expander("Methodology and measurement checks"):
        meas = s["measurement"]
        st.markdown(f"- **Measurement consistency:** {meas['identical_inputs_conflicting_labels']} identical feature vectors "
                    f"carry different priority labels ({meas['rows_with_conflicting_labels']} rows); "
                    f"{meas['rate_values_out_of_range']} rate values outside [0, 1]; constant features: {meas['constant_features']}.")
        st.markdown("- **Sampling:** NSL-KDD was built from KDD'99 by removing duplicates and resampling by difficulty "
                    "(Tavallaee et al., 2009), so class frequencies do not match a real SOC alert stream.")
        st.markdown("- **Historical:** the traffic comes from a 1998 DARPA simulation; attack types and volumes are dated.")
        st.markdown("- **Mitigation variants:** baseline (no weights), class weighting n/(k·n_c), and Kamiran-Calders "
                    "reweighing w = P(a)P(y)/P(a,y). Stratified sampling is used for the train/test split.")
        st.markdown("- **Imbalance ≠ unfairness:** imbalance is a *potential* source of harm; the Fairness & "
                    "Explainability layer checks whether it actually causes unequal error rates.")
