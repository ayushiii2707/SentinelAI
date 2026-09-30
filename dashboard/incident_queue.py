"""Incident Queue: the analyst's view — ranked incidents with the reasons behind each ranking."""
import altair as alt
import pandas as pd
import streamlit as st

import config
from core.glossary import (ATTACK_INFO, ATTACK_SHORT, CATEGORY_INFO, FAMILIES, FEATURE_INFO, FLAG_INFO, plain_summary,
                           source_location)
from core.preprocessing import ensure_dataset, load_raw
from dashboard import components as ui
from dashboard.components import C, J


def _feat(row) -> str:
    return f"<b>{row['feature']} = {row['feature_value']}</b> ({FEATURE_INFO.get(row['feature'], '').lower()})"


def explain_incident(inc: pd.DataFrame, local: pd.DataFrame, iid: str):
    r = inc.set_index("incident_id").loc[iid]
    tier = r["pred_priority"]
    selected = tier in config.SELECTED_TIERS
    ui.card_row([
        {"label": "Prediction", "value": "Investigate now" if selected else "Queue", "small": True,
         "caption": f"Ground truth: {r['true_priority']} ({r['attack_label']})", "accent": ui.TIER_COLORS[tier]},
        {"label": "Priority", "value": tier, "accent": ui.TIER_COLORS[tier],
         "caption": "The tier the model gave this alert"},
        {"label": "Confidence", "value": f"{r['pred_probability']:.1%}",
         "caption": f"How sure the model is of {tier}. Urgency score (HIGH or CRITICAL) = {r['selection_score']:.1%}"},
        {"label": "Network segment", "value": r["group"],
         "caption": f"Model score: average alert {r['base_logit']:.1f} → this alert {r['pred_logit']:.1f}"},
    ])
    ui.insight(bullets=[
        "<b>Prediction</b> — 'Investigate now' means the model put it in HIGH or CRITICAL, so it goes to the top of the "
        "analyst's list; 'Queue' means it waits behind urgent alerts.",
        f"<b>Confidence</b> — the model's probability for its chosen tier. {r['pred_probability']:.0%} means it is "
        + ("very sure." if r["pred_probability"] > 0.9 else "not fully sure — a good case for a human look."),
        "<b>Model score</b> — the model's internal score (log-odds) for this tier. Every alert starts from the "
        "average value; each feature then pushes it up or down. The chart below shows those pushes.",
    ])
    lx = local[local["incident_id"] == iid]
    pos = lx[lx["shap_value"] > 0].nlargest(config.TOP_K_CONTRIBUTORS, "shap_value")
    neg = lx[lx["shap_value"] < 0].nsmallest(config.TOP_K_CONTRIBUTORS, "shap_value")
    both = pd.concat([pos, neg]).assign(direction=lambda d: d["shap_value"].gt(0).map(
        {True: f"Pushes towards {tier}", False: f"Pushes away from {tier}"}))
    c = alt.Chart(both).mark_bar(cornerRadius=3).encode(
        y=alt.Y("feature:N", sort=alt.EncodingSortField("shap_value", order="descending"), title=None),
        x=alt.X("shap_value:Q", title=f"Contribution to the {tier} score"),
        color=alt.Color("direction:N", scale=alt.Scale(domain=[f"Pushes towards {tier}", f"Pushes away from {tier}"],
                                                       range=[ui.ACCENT, ui.SERIES[7]]), title=None),
        tooltip=["feature", "feature_value", alt.Tooltip("shap_value:Q", format="+.3f")])
    ui.chart(c, 320)
    why = "The model chose <b>" + tier + "</b> mainly because of " + ", ".join(_feat(x) for _, x in pos.head(3).iterrows())
    if len(neg):
        why += ". Pointing the other way were " + ", ".join(_feat(x) for _, x in neg.head(2).iterrows())
    why += "."
    verdict = ("This matches the ground truth." if tier == r["true_priority"] else
               f"<b>The ground truth is {r['true_priority']}</b>, so these reasons misled the model — exactly the kind of "
               "case a human analyst must catch.")
    ui.insight(
        shows="A SHAP explanation: how much each recorded feature of this alert pushed the model towards (blue) or away "
              f"from (red) the {tier} tier.",
        read="Longer bar = stronger influence. The blue bars are the model's reasons for its decision; the red bars are "
             "evidence against it. Hover a bar for the exact value.",
        result=why + " " + verdict)
    a, b = st.columns(2)
    with a:
        st.markdown("**Top positive contributors** (reasons for the decision)")
        st.dataframe(pos.assign(meaning=pos["feature"].map(FEATURE_INFO))[["feature", "feature_value", "shap_value", "meaning"]]
                     .round(3), hide_index=True, width="stretch")
    with b:
        st.markdown("**Top negative contributors** (evidence against it)")
        st.dataframe(neg.assign(meaning=neg["feature"].map(FEATURE_INFO))[["feature", "feature_value", "shap_value", "meaning"]]
                     .round(3), hide_index=True, width="stretch")


@st.cache_data(show_spinner=False)
def _raw_records():
    """The original dataset rows, indexed by incident ID (read-only lookup, no metrics computed)."""
    ensure_dataset()   # downloads NSL-KDD on first use (e.g. right after cloning the repository)
    return pd.concat([load_raw("train"), load_raw("novel")]).set_index("incident_id")


def incident_details(iid: str):
    """What the incident actually is: attack, category, plain-English summary and the full 41-field record."""
    raw = _raw_records()
    if iid not in raw.index:
        st.warning(f"{iid} is not in the dataset.")
        return
    r = raw.loc[iid]
    preds = C("pipeline", "test_predictions").set_index("incident_id")
    label, cat, prio = r["attack_label"], r["attack_category"], r["priority"]
    st.markdown(
        f'<div class="sa-panel" style="box-shadow: inset 4px 0 0 {ui.TIER_COLORS[prio]}">'
        f'<div class="sa-kicker">What is {ui.esc(iid)}?</div>'
        f'<div style="font-size:1.35rem;font-weight:800;margin:.2rem 0">{ui.esc(label)} '
        f'<span style="font-weight:500;color:{ui.INK2};font-size:1rem">· {ui.esc(CATEGORY_INFO.get(cat, cat))} · '
        f'true priority {ui.esc(prio)}</span></div>'
        f'<div style="color:{ui.INK};margin-bottom:.45rem">{ui.esc(ATTACK_INFO.get(label, "No description available."))}</div>'
        f'<div style="color:{ui.INK2}"><b>The recorded connection:</b> {ui.esc(plain_summary(r))}</div>'
        f'<div class="sa-muted" style="margin-top:.45rem">Source: {ui.esc(source_location(iid))}</div></div>',
        unsafe_allow_html=True)
    if iid in preds.index:
        p = preds.loc[iid]
        correct = p["pred_priority"] == prio
        if correct:
            ui.banner(f"The model ranked it {p['pred_priority']} — correct.", "PASS")
        elif prio in config.SELECTED_TIERS and p["pred_priority"] not in config.SELECTED_TIERS:
            ui.banner(f"MISSED: the model ranked this {prio} incident as {p['pred_priority']} "
                      f"(P(HIGH or CRITICAL) = {p['selection_score']:.1%}). An analyst would only catch it by reviewing "
                      "lower-priority alerts.", "FAIL")
        else:
            ui.banner(f"The model ranked it {p['pred_priority']}; the true priority is {prio}.", "PARTIAL")
    with st.expander(f"Full record — all 41 recorded values for {iid}", expanded=False):
        rows = []
        for fam, cols in FAMILIES.items():
            for c in cols:
                val = r[c]
                meaning = FEATURE_INFO[c] + (f" — {FLAG_INFO.get(val, '')}" if c == "flag" else "")
                rows.append({"group": fam, "feature": c, "value": str(val), "meaning": meaning})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", height=420)


def render():
    e7 = J("drift_monitor", "summary")
    inc, local = C("fairness_xai", "shap_incidents"), C("fairness_xai", "shap_local_explanations")
    ui.page_header("Operations", "Incident Queue",
                   "What an analyst sees: incidents ranked by the model's urgency score, each with the evidence behind "
                   "its ranking. The model recommends; the analyst decides.")
    if e7["current_status"] == "HUMAN REVIEW REQUIRED":
        ui.banner("Drift Monitor: HUMAN REVIEW REQUIRED — treat rankings as advisory only.", e7["current_status"],
                  e7["governance_action"])

    lookup = st.text_input("Look up any incident by ID", placeholder="e.g. INC-056250", key="q_lookup",
                           help="Any ID from the held-out test set (INC-…) or the later traffic (NOV-…).").strip().upper()
    f1, f2, f3 = st.columns([1, 1, 2])
    with f1:
        tiers = st.multiselect("Predicted priority", config.PRIORITY_ORDER, default=config.PRIORITY_ORDER, key="q_tiers")
    with f2:
        groups = st.multiselect("Network segment", sorted(inc["group"].unique()), default=sorted(inc["group"].unique()),
                                key="q_groups")
    with f3:
        mism = st.toggle("Only show incidents where the model disagrees with ground truth", key="q_mism")
    q = inc[inc["pred_priority"].isin(tiers) & inc["group"].isin(groups)]
    if mism:
        q = q[q["pred_priority"] != q["true_priority"]]
    q = q.sort_values("selection_score", ascending=False)

    ui.card_row([
        {"label": "Alerts in view", "value": f"{len(q):,}", "caption": f"of {len(inc):,} held-out incidents with stored explanations"},
        {"label": "Investigate now", "value": int(q["pred_priority"].isin(config.SELECTED_TIERS).sum()),
         "caption": "Predicted HIGH or CRITICAL", "accent": ui.TIER_COLORS["CRITICAL"]},
        {"label": "Model ≠ ground truth", "value": int((q["pred_priority"] != q["true_priority"]).sum()),
         "caption": "Cases where analyst judgement matters most", "accent": ui.STATUS["warning"]},
    ])

    q = q.assign(what_it_is=q["attack_label"].map(ATTACK_SHORT))
    view = q[["incident_id", "pred_priority", "selection_score", "pred_probability", "group", "true_priority",
              "attack_label", "what_it_is"]]
    ev = st.dataframe(
        view, hide_index=True, width="stretch", height=360, on_select="rerun", selection_mode="single-row",
        key="q_table",
        column_config={
            "incident_id": st.column_config.TextColumn("Incident"),
            "pred_priority": st.column_config.TextColumn("AI priority"),
            "selection_score": st.column_config.ProgressColumn("Urgency score", min_value=0, max_value=1, format="%.2f",
                                                               help="P(HIGH) + P(CRITICAL)"),
            "pred_probability": st.column_config.NumberColumn("Confidence", format="%.2f"),
            "group": st.column_config.TextColumn("Segment"),
            "true_priority": st.column_config.TextColumn("Ground truth"),
            "attack_label": st.column_config.TextColumn("Attack label"),
            "what_it_is": st.column_config.TextColumn("What the attack is", width="large"),
        })
    ui.insight(bullets=[
        "<b>Each row is one security alert</b>, sorted so the most urgent is at the top — the order an analyst would work.",
        "<b>AI priority</b> is the model's ranking; <b>Urgency score</b> is its probability that the alert is HIGH or "
        "CRITICAL (a full bar = certain). <b>Confidence</b> is how sure it is of the tier it chose.",
        "<b>Ground truth</b> and <b>Attack label</b> show what the alert really was, so you can judge the model. "
        "<b>What the attack is</b> explains the attack name in plain words (e.g. <i>teardrop</i> = malformed packet "
        "fragments that crash a computer; <i>neptune</i> = a SYN flood; <i>normal</i> = no attack).",
        "Click any row (or type an ID above) to see what that alert really is and why the model ranked it that way. "
        "The queue holds 400 held-out alerts (100 of each true priority) for which explanations were stored.",
    ])
    rows = ev.selection.rows if ev and hasattr(ev, "selection") else []
    if lookup:
        iid = lookup
    elif len(q) == 0:
        st.info("No incidents match the filters.")
        return
    else:
        iid = view.iloc[rows[0]]["incident_id"] if rows else view.iloc[0]["incident_id"]
    st.markdown(f"#### Incident details · {iid}")
    incident_details(iid)
    st.markdown(f"#### Why the model ranked it this way · {iid}")
    if iid in set(inc["incident_id"]):
        explain_incident(inc, local, iid)
    else:
        st.info("A per-feature SHAP explanation is stored only for the 400 incidents in the queue. "
                "Pick one of those to see its explanation.")
