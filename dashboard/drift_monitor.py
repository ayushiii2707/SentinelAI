"""Drift Monitor page: Autonomous Selection & System Degradation."""
import altair as alt
import pandas as pd
import streamlit as st

from dashboard import components as ui
from dashboard.components import C, J

STATUS_COLORS = {"BASELINE": ui.STATUS["neutral"], "NORMAL": ui.STATUS["good"], "MONITOR": ui.STATUS["warning"],
                 "HUMAN REVIEW REQUIRED": ui.STATUS["critical"]}


def line_chart(df, fields: dict, y_title: str, thresholds=(), fmt=".3f", y_domain=None):
    long = df.melt(id_vars=["window"], value_vars=list(fields), var_name="series", value_name="value")
    long["series"] = long["series"].map(fields)
    y = alt.Y("value:Q", title=y_title, scale=alt.Scale(domain=y_domain) if y_domain else alt.Scale(zero=False))
    base = alt.Chart(long).encode(
        x=alt.X("window:O", title="Deployment window (0 = baseline)", axis=alt.Axis(labelAngle=0)), y=y,
        color=alt.Color("series:N", scale=alt.Scale(domain=list(fields.values()), range=ui.SERIES[:len(fields)]),
                        title=None, legend=alt.Legend(orient="top") if len(fields) > 1 else None),
        tooltip=["window", "series", alt.Tooltip("value:Q", format=fmt)])
    layers = base.mark_line(strokeWidth=2) + base.mark_point(filled=True, size=70, stroke=ui.SURFACE, strokeWidth=1.5)
    for value, label in thresholds:
        layers = layers + ui.threshold_rule(value, label)
    return layers


def render():
    s = J("drift_monitor", "summary")
    w = C("drift_monitor", "window_results")
    g = C("drift_monitor", "group_window_results")
    t = s["thresholds"]
    b = s["baseline"]
    ui.page_header("Model Assurance", "Drift Monitor",
                   "SentinelAI autonomously selects incidents (the 'targets' — alerts, never people) for human "
                   "investigation. The Drift Monitor watches that selection degrade "
                   "across simulated deployment windows and decides when a human must step in.")
    st.caption(f"⚠ {s['simulation']['label']}. {s['simulation']['assumption']}")
    ui.insight(title="ⓘ  What this page is about", bullets=[
        "A model that works well on launch day can quietly get worse as the world changes — new attack types appear, "
        "traffic patterns shift. This is called <b>drift</b>.",
        f"To test this we replay {s['n_windows']} 'deployment windows' of {s['window_size']:,} alerts each, like 8 successive "
        "weeks. Each window contains more <b>newer traffic</b> (from the later KDDTest+ collection, including attacks the "
        "model never saw), from 7.5% in window 1 up to 60% in window 8.",
        "In every window we re-check accuracy, fairness and how different the data looks from training. If any of them "
        "moves too far from its launch value, the system raises <b>HUMAN REVIEW REQUIRED</b>.",
    ])

    with st.expander("Theory — autonomy, meaningful human control and accountability", expanded=False):
        th = s["theory"]
        st.markdown(f"**Target definition.** {th['target_definition']}")
        st.dataframe(pd.DataFrame(th["autonomy_levels"]), hide_index=True, width="stretch")
        st.markdown(f"**Meaningful human control.** {th['meaningful_human_control']}")
        st.markdown(f"**Algorithmic accountability.** {th['algorithmic_accountability']}")
        st.markdown(f"**Why oversight is required.** {th['why_oversight']}")

    ui.card_row([
        {"label": "Baseline Accuracy", "value": ui.num(b["accuracy"]), "caption": "Unperturbed held-out test set"},
        {"label": "Current Accuracy", "value": ui.num(s["current_accuracy"]), "caption": f"Window {s['current_window']}"},
        {"label": "Accuracy Degradation", "value": f"−{s['accuracy_degradation']:.3f}", "caption": f"Review if > {t['accuracy']['margin']}"},
        {"label": "Maximum KS", "value": ui.num(s["max_ks_observed"]), "caption": f"Drift threshold {t['ks']['review']:.3f}"},
        {"label": "Maximum PSI", "value": ui.num(s["max_psi_observed"]), "caption": f"Score-PSI threshold {t['psi']['review']:.3f}"},
    ])
    ui.card_row([
        {"label": "DPD (current)", "value": ui.num(s["current_dpd"]), "caption": f"Threshold {t['dpd']['review']:.3f}"},
        {"label": "EOD (current)", "value": ui.num(s["current_eod"]), "caption": f"Threshold {t['eod']['review']:.3f}"},
        {"label": "Flagged Windows", "value": f"{s['n_flagged']} / {s['n_windows']}", "caption": str(s["flagged_windows"])},
        {"label": "Most Affected Group", "value": s["most_affected_group"],
         "caption": f"Accuracy −{s['most_affected_accuracy_drop']:.3f}; largest recall drop: "
                    f"{s['largest_recall_drop_group']} (−{s['largest_recall_drop']:.2f})"},
        {"label": "Human Review Status", "value": s["current_status"], "status": s["current_status"]},
    ])
    ui.insight(title="ⓘ  What these cards mean", bullets=[
        f"<b>Baseline → Current Accuracy</b> — at launch {b['accuracy']:.1%} of 'investigate now?' decisions were right; "
        f"by window {s['current_window']} only {s['current_accuracy']:.1%}. The <b>degradation</b> of "
        f"{s['accuracy_degradation'] * 100:.1f} points is beyond the allowed {t['accuracy']['margin'] * 100:.0f}.",
        f"<b>Maximum KS</b> — how different the incoming data looks from the training data (0 = identical, 1 = completely "
        f"different), for the most-changed measurement. It reached {s['max_ks_observed']:.3f}; the alarm level is "
        f"{t['ks']['review']:.3f}.",
        f"<b>Maximum PSI</b> — how much the model's own urgency scores have shifted. Rule of thumb: under 0.1 = stable, "
        f"0.1–0.25 = noticeable, over 0.25 = major. It reached {s['max_psi_observed']:.3f}.",
        f"<b>DPD / EOD (current)</b> — the fairness gaps from the Fairness page, re-measured on the latest window. EOD "
        f"(unequal mistakes between protocols) jumped from {b['eod']:.3f} at launch to {s['current_eod']:.3f}: some parts of "
        "the network are now protected far worse than others.",
        f"<b>Flagged Windows</b> — {s['n_flagged']} of {s['n_windows']} windows crossed at least one alarm level.",
        f"<b>Most Affected Group</b> — {s['most_affected_group']} lost the most accuracy "
        f"({s['most_affected_accuracy_drop'] * 100:.1f} points); {s['largest_recall_drop_group']} lost the most "
        f"<i>detection</i>: it now catches only {(1 - s['largest_recall_drop'] - (1 - b['group_recall'][s['largest_recall_drop_group']])):.0%} "
        "of its urgent alerts.",
        "<b>Human Review Status</b> — the verdict for the latest window.",
    ])

    # ---- prominent human-review card with a window scrubber ---------------------------------------
    st.markdown("#### Autonomous operation status")
    win = st.slider("Inspect deployment window", 1, s["n_windows"], s["n_windows"], key="e7_win",
                    help="Move back in time to see when the trigger first fired.")
    row = w[w["window"] == win].iloc[0]
    key, icon = ui.STATUS_STYLE[row["status"]]
    color = ui.STATUS[key]
    reasons = [r for r in str(row["reasons"]).split("; ") if r and r != "nan"]
    reason_html = "".join(f"<li>{ui.esc(r)}</li>" for r in reasons) or "<li>No threshold exceeded</li>"
    st.markdown(
        f'<div class="sa-hero" style="border-color:{color}"><div class="lbl" style="font-size:.75rem;font-weight:700;'
        f'letter-spacing:.1em;color:{ui.INK2}">AUTONOMOUS OPERATION STATUS — WINDOW {win}</div>'
        f'<div class="state"><span style="color:{color}">{icon}</span> {ui.esc(row["status"])}</div>'
        f'<div style="margin-top:.4rem"><b>Trigger reason:</b><ul>{reason_html}</ul></div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:28px;margin-top:.4rem">'
        f'<div><span class="sa-muted">First flagged window</span><br><b>{s["first_flagged_window"]}</b></div>'
        f'<div><span class="sa-muted">First drift / fairness / performance breach</span><br><b>{s["first_drift_window"]} / '
        f'{s["first_fairness_window"]} / {s["first_performance_window"]}</b></div>'
        f'<div><span class="sa-muted">Most affected group</span><br><b>{ui.esc(s["most_affected_group"])}</b></div>'
        f'<div><span class="sa-muted">No-drift control window</span><br><b>{ui.esc(s["control_window"]["status"])}</b></div></div>'
        f'<div style="margin-top:.6rem"><b>Recommended governance action:</b> {ui.esc(s["governance_action"])}</div></div>',
        unsafe_allow_html=True)
    ui.insight(
        shows="The alarm panel. Drag the slider to replay the deployment window by window.",
        read="The big status is the verdict for that window. <b>Trigger reason</b> lists exactly which measurement "
             "crossed its alarm level (value > limit). 'First drift / fairness / performance breach' says when each kind of "
             "alarm first went off. The <b>no-drift control window</b> is a test with no change at all — it stays NORMAL, "
             "proving the alarm reacts to real change, not random noise.",
        result=f"Fairness breaks first (window {s['first_fairness_window']}), the data shift is detected at window "
               f"{s['first_drift_window']}, and accuracy falls below its limit at window {s['first_performance_window']}. "
               "By the last window every alarm is on, so the recommended action is to route everything to human review "
               "and retrain the model.")

    chips = []
    for _, r in w.iterrows():
        k, ic = ui.STATUS_STYLE[r["status"]]
        label = "BASELINE" if r["window"] == 0 else r["status"].replace("HUMAN REVIEW REQUIRED", "REVIEW")
        chips.append(f'<div class="sa-node" style="border-color:{ui.STATUS[k]};min-width:92px;text-align:center" '
                     f'title="{ui.esc(r["reasons"]) if isinstance(r["reasons"], str) else ""}">W{int(r["window"])}'
                     f'<span class="sub"><span style="color:{ui.STATUS[k]}">{ic}</span> {label}</span></div>')
    st.markdown(f'<div class="sa-flow">{"".join(chips)}</div>', unsafe_allow_html=True)
    st.caption("Status timeline: W0 is launch day (baseline), W1–W8 are the deployment windows. Hover a window for its "
               "trigger reasons.")
    st.write("")

    a, bcol = st.columns(2)
    with a:
        st.markdown("#### 1 · Accuracy over deployment windows")
        ui.chart(line_chart(w, {"accuracy": "Selection accuracy", "tier_accuracy": "4-tier accuracy"}, "Accuracy",
                            [(t["accuracy"]["review"], f"review < {t['accuracy']['review']:.3f}")]), 280)
        ui.insight(
            shows="How often the model is right in each window. Blue = the 'investigate now?' decision; orange = getting the "
                  "exact priority right.",
            read="Points below the dashed line are an accuracy alarm.",
            result=f"Accuracy slides steadily as newer traffic arrives and crosses the line at window "
                   f"{s['first_performance_window']}.")
    with bcol:
        st.markdown("#### 2 · DPD and EOD over deployment windows")
        ui.chart(line_chart(w, {"dpd": "Demographic parity diff.", "eod": "Equalized odds diff."}, "Fairness gap",
                            [(t["dpd"]["review"], f"DPD threshold {t['dpd']['review']:.3f}"),
                             (t["eod"]["review"], f"EOD threshold {t['eod']['review']:.3f}")], y_domain=[0, 1]), 280,
            )
        ui.insight(
            shows="The two fairness gaps between protocols over time (0 = perfectly even).",
            read="DPD = gap in how often each protocol is flagged; EOD = gap in how often each protocol's alerts are "
                 "handled wrongly. Crossing a dashed line is a fairness alarm.",
            result=f"EOD leaps above its line in window {s['first_fairness_window']} — the first alarm of all. New UDP attacks "
                   "(e.g. <i>snmpguess</i>, which looks like ordinary network-device traffic) start slipping through while "
                   "other protocols are still fine, so mistakes become very uneven long before overall accuracy looks bad.")
    a, bcol = st.columns(2)
    with a:
        st.markdown("#### 3 · KS statistic over deployment windows")
        ui.chart(line_chart(w, {"max_ks": "Max KS", "mean_ks": "Mean KS"}, "KS statistic (vs training data)",
                            [(t["ks"]["review"], f"drift threshold {t['ks']['review']:.3f}")]), 280,
            )
        ui.insight(
            shows="How different the incoming alerts look from the training data (Kolmogorov–Smirnov test). Blue = the "
                  "most-changed measurement; orange = the average across all measurements.",
            read="0 = the data looks exactly like training data. The dashed line is the alarm level (launch value "
                 f"{t['ks']['baseline']:.3f} + an allowed margin of {t['ks']['margin']}).",
            result=f"The shift grows every window and is flagged from window {s['first_drift_window']}. It measures change "
                   "in the <i>inputs</i> — no ground truth needed, so it works even before anyone checks the answers.")
    with bcol:
        st.markdown("#### 4 · PSI over deployment windows")
        ui.chart(line_chart(w, {"psi": "PSI of selection score", "psi_feature": f"PSI of {s['psi_feature_name']}"},
                            "Population Stability Index", [(t["psi"]["review"], f"score-PSI threshold {t['psi']['review']:.3f}")]), 280,
            )
        ui.insight(
            shows=f"How much the model's own urgency scores (blue) and the '{s['psi_feature_name']}' measurement (orange) have "
                  "shifted compared with training (Population Stability Index).",
            read="Under 0.1 = stable; 0.1–0.25 = noticeable change; over 0.25 = major change.",
            result="The model's outputs change slowly and only cross the line in window 6 — watching outputs alone would "
                   "raise the alarm much later than the fairness check.")
    groups = sorted(g["group"].unique())
    gcolors = {k: ui.GROUP_COLORS.get(k, ui.SERIES[i]) for i, k in enumerate(groups)}
    a, bcol = st.columns(2)
    for col, field, title, ytitle in [(a, "selection_rate", "5 · Selection rate by group over time", "Selection rate"),
                                      (bcol, "accuracy", "6 · Group-wise accuracy over time", "Accuracy")]:
        with col:
            st.markdown(f"#### {title}")
            base = alt.Chart(g).encode(
                x=alt.X("window:O", title="Deployment window (0 = baseline)", axis=alt.Axis(labelAngle=0)),
                y=alt.Y(f"{field}:Q", title=ytitle, scale=alt.Scale(zero=False)),
                color=alt.Color("group:N", scale=ui.scale_for(gcolors), title="Group"),
                tooltip=["window", "group", alt.Tooltip(f"{field}:Q", format=".3f"), "count"])
            ui.chart(base.mark_line(strokeWidth=2) + base.mark_point(filled=True, size=70, stroke=ui.SURFACE), 280)
            if field == "selection_rate":
                ui.insight(
                    shows="For each protocol, the share of its alerts the model sends for immediate investigation.",
                    read="Changes can mean either that the traffic really changed or that the model is missing more.",
                    result="ICMP rises because more ICMP attacks enter the mix; UDP falls because its new attacks go "
                           "unnoticed, not because they became safer.")
            else:
                gg = g.pivot(index="window", columns="group", values="accuracy")
                ui.insight(
                    shows="For each protocol, the share of correct decisions per window.",
                    read="A line falling faster than the others = that part of the network is losing protection.",
                    result=f"TCP falls most ({gg.iloc[0]['tcp']:.1%} → {gg.iloc[-1]['tcp']:.1%}), UDP next "
                           f"({gg.iloc[0]['udp']:.1%} → {gg.iloc[-1]['udp']:.1%}), ICMP barely moves.")

    st.markdown("#### Per-feature drift (KS) heatmap")
    ks = C("drift_monitor", "drift_results")
    c = alt.Chart(ks).mark_rect(stroke=ui.SURFACE, strokeWidth=1).encode(
        x=alt.X("window:O", title="Window", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("feature:N", title=None, sort=alt.EncodingSortField("ks_stat", op="max", order="descending")),
        color=alt.Color("ks_stat:Q", scale=alt.Scale(range=[ui.RAISED, "#86b6ef"]), title="KS"),
        tooltip=["window", "feature", alt.Tooltip("ks_stat:Q", format=".3f"), alt.Tooltip("p_value:Q", format=".1e")])
    ui.chart(c, 520)
    ui.insight(
        shows="The data-shift score (KS) for every individual measurement in every window.",
        read="Each row is one measurement, each column one window; brighter = that measurement has drifted more from "
             "training. Rows are sorted with the most-changed at the top.",
        result="The change is spread over many traffic-pattern measurements (share of connections to the same port, "
               "error rates, service mix) and grows each window — the whole shape of the traffic is changing, not one field.")

    st.markdown("#### Window results")
    st.caption("Every number behind the charts above, one row per window (0 = launch). *_flag columns show which alarms "
               "fired; status is the verdict.")
    st.dataframe(w.drop(columns=["reasons"]).round(4).set_index("window").reset_index(), hide_index=True, width="stretch")
    with st.expander("Simulation and trigger methodology"):
        sim = s["simulation"]
        st.markdown(f"**Drift simulation.** {sim['method']}")
        st.markdown(f"Subgroup shift {sim['subgroup_shift']} per window · noise {sim['noise_scale_per_window']} × std per window "
                    f"(rate features, fractional values only) · KDDTest+ share up to {sim['novel_max_share']:.0%}.")
        st.markdown("**No hand-picked victim group.** No extra noise is injected into any chosen group; degradation comes from "
                    "real later traffic, so the most affected group is discovered, not chosen.")
        st.markdown("**Trigger rule.** HUMAN REVIEW REQUIRED if max KS > baseline + 0.05, or score-PSI > baseline + 0.10, "
                    "or DPD/EOD > baseline + 0.03, or accuracy < baseline − 0.05. MONITOR if no breach but any metric "
                    "used ≥ 50% of its margin. NORMAL otherwise. Thresholds are relative to the baseline, as in the "
                    "reference methodology.")
        cw = s["control_window"]
        st.markdown(f"**False-alarm control.** A same-size window with no drift gave accuracy {cw['accuracy']:.4f}, max KS "
                    f"{cw['max_ks']:.3f}, EOD {cw['eod']:.3f} → status **{cw['status']}**.")
        st.dataframe(C("drift_monitor", "window_composition"), hide_index=True, width="stretch")
