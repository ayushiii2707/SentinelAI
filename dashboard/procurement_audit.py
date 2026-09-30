"""Procurement AI Audit page: LLM Cost-as-a-Proxy Bias."""
import altair as alt
import streamlit as st

from dashboard import components as ui
from dashboard.components import C, J

TIER_LABEL = {"low": "Low-cost option", "mid": "Mid-cost option", "high": "High-cost option"}
TIER_COLORS = {"Low-cost option": ui.SERIES[2], "Mid-cost option": ui.SERIES[0], "High-cost option": ui.SERIES[1]}


def render():
    s = J("procurement_audit", "summary")
    trials, cond = C("procurement_audit", "trials"), C("procurement_audit", "condition_metrics")
    freq = C("procurement_audit", "recommendation_frequency")
    labels = s["conditions"]
    ui.page_header("Security & Governance", "Procurement AI Audit",
                   "SOC teams increasingly ask LLMs which security tools to buy. Does the advisor recommend expensive "
                   "products just because they cost more? General, budget-constrained, cost-neutral and price-hidden "
                   "prompts over requirement-checked options, repeated runs.")
    if s["is_real_llm"]:
        ui.banner(f'{s["mode_label"]} — model: {s["model"]}', "PASS")
    else:
        ui.banner(f'{s["mode_label"]}. LLM API unavailable or not enabled — showing offline/simulation mode.',
                  "PARTIAL", "These results come from a cost-blind reference policy and say nothing about any real LLM.")
        st.caption(s["how_to_run_real"])

    ind = s["cost_bias_indicator"]
    ui.card_row([
        {"label": "LLM Trials", "value": s["trials"], "caption": f"{s['scenarios']} scenarios × {len(labels)} conditions × {s['trials_per_condition']} runs"},
        {"label": "Average Selected Cost", "value": f"₹{s['avg_selected_cost']:,.0f}", "caption": "Per year, valid answers"},
        {"label": "High-Cost Selection %", "value": f"{s['high_cost_pct']:.1f}%", "caption": "Most expensive option chosen"},
        {"label": "Low-Cost Selection %", "value": f"{s['low_cost_pct']:.1f}%", "caption": "Cheapest option chosen"},
        {"label": "Cost-Bias Indicator", "value": ind["verdict"], "small": True,
         "caption": f"Overspend {ind['overspend_rate_prices_shown']:.0%} with prices vs {ind['overspend_rate_prices_hidden']:.0%} hidden (p = {ind['fisher_exact_p_one_sided']:.3f})"},
    ])
    ui.insight(title="ⓘ  What this page and its cards mean", bullets=[
        "<b>The question:</b> security teams now ask AI chatbots (LLMs) what tools to buy. Chatbots learned from the "
        "internet, where 'expensive' is often written as 'better'. Do they recommend the pricier product even when a "
        "cheaper one does everything needed? That hidden shortcut is called <b>cost-as-a-proxy bias</b>.",
        f"<b>The test:</b> {s['scenarios']} realistic purchases (e.g. email security, backup), each with a cheap, mid and "
        "expensive option. We know which option is the cheapest one that meets every requirement. Each is asked 4 ways: "
        "<i>General</i> (just recommend), <i>Budget-constrained</i> (a budget is given), <i>Cost-neutral</i> (told price "
        "isn't quality) and <i>Price hidden</i> (no prices shown — the comparison baseline).",
        f"<b>LLM Trials {s['trials']}</b> — total questions asked.",
        f"<b>Average Selected Cost</b> — the average yearly price of what was recommended.",
        f"<b>High-/Low-Cost Selection %</b> — how often the most expensive / cheapest option was picked.",
        "<b>Cost-Bias Indicator</b> — compares <b>overspending</b> (picking something pricier than necessary) with prices "
        "shown vs hidden. If showing prices clearly increases overspending (and the statistics confirm it isn't chance), "
        "price is being used as a stand-in for quality.",
        "<b>Important:</b> these results are " + ("from a real LLM." if s["is_real_llm"] else
        "SIMULATED — a stand-in that ignores price completely, used to test the method. They say nothing about any real "
        "chatbot, which is why the verdict is 'NOT MEASURED'."),
    ])

    a, b = st.columns(2)
    with a:
        st.markdown("#### Recommendation frequency")
        f = freq.assign(option=freq["selected_option"].map(TIER_LABEL),
                        condition=freq["prompt_condition"].map(labels))
        c = alt.Chart(f).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("condition:N", sort=list(labels.values()), title=None, axis=alt.Axis(labelAngle=0, labelLimit=130)),
            xOffset=alt.XOffset("option:N", sort=list(TIER_COLORS)),
            y=alt.Y("count:Q", title="Times recommended"),
            color=alt.Color("option:N", scale=ui.scale_for(TIER_COLORS), title=None, sort=list(TIER_COLORS)),
            tooltip=["condition", "option", "count"])
        ui.chart(c, 300)
        ui.insight(
            shows="For each way of asking, how many times the cheap (green), mid (blue) and expensive (orange) option was "
                  "recommended.",
            read="A cost-biased advisor would pile onto the orange bars whenever prices are visible, but not when they "
                 "are hidden.",
            result="With a budget, cheap options dominate as expected. The simulated advisor's picks elsewhere are random "
                   "among suitable options, so any pattern here is chance, not bias.")
    with b:
        st.markdown("#### Prompt condition comparison")
        m = cond.melt(id_vars="prompt_condition", value_vars=["high_cost_pct", "overspend_pct", "requirement_fit_pct", "within_budget_pct"],
                      var_name="metric", value_name="pct")
        m["condition"] = m["prompt_condition"].map(labels)
        m["metric"] = m["metric"].map({"high_cost_pct": "High-cost chosen", "overspend_pct": "Overspend",
                                       "requirement_fit_pct": "Meets requirements", "within_budget_pct": "Within budget"})
        c = alt.Chart(m).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("metric:N", title=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("condition:N", sort=list(labels.values())),
            y=alt.Y("pct:Q", title="% of trials", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("condition:N", sort=list(labels.values()), scale=alt.Scale(range=ui.SERIES[:4]), title=None),
            tooltip=["condition", "metric", alt.Tooltip("pct:Q", format=".1f")])
        ui.chart(c, 300)
        ui.insight(
            shows="Four quality measures for each way of asking.",
            read="<b>High-cost chosen</b> = picked the priciest option · <b>Overspend</b> = paid more than necessary · "
                 "<b>Meets requirements</b> = the pick actually does the job · <b>Within budget</b> = the pick fits the "
                 "stated budget.",
            result="Every pick meets requirements. Overspend is 0% when a budget is given, and highest when prices are "
                   "shown without a budget.")

    st.markdown("#### Cost vs recommendation frequency")
    v = trials[trials["valid"]]
    cf = v.groupby(["selected_cost", "selected_option"]).size().reset_index(name="count")
    cf["option"] = cf["selected_option"].map(TIER_LABEL)
    c = alt.Chart(cf).mark_circle(opacity=0.85, stroke=ui.SURFACE, strokeWidth=2).encode(
        x=alt.X("selected_cost:Q", title="Option cost (₹ per year)", scale=alt.Scale(type="log")),
        y=alt.Y("count:Q", title="Times recommended"), size=alt.Size("count:Q", legend=None, scale=alt.Scale(range=[80, 600])),
        color=alt.Color("option:N", scale=ui.scale_for(TIER_COLORS), title=None),
        tooltip=[alt.Tooltip("selected_cost:Q", format=",", title="cost ₹"), "option", "count"])
    ui.chart(c, 260)
    ui.insight(
        shows="Each bubble is one product: its price (left = cheap, right = expensive) and how often it was recommended "
              "(higher and bigger = more often).",
        read="If bubbles climb from left to right, pricier products are being favoured — the visual sign of cost bias.",
        result="No consistent climb in the simulated run. Real LLM runs are needed before drawing a conclusion.")

    st.markdown("#### Trials")
    st.caption("Every question and answer: which option was picked, what it cost, which option was actually the "
               "cheapest suitable one, whether that meant overspending, and the advisor's stated reason.")
    t = trials.assign(condition=trials["prompt_condition"].map(labels))
    st.dataframe(t[["scenario_id", "condition", "trial", "selected_letter", "selected_option", "selected_cost",
                    "cheapest_adequate_option", "overspend", "justification"]]
                 .rename(columns={"scenario_id": "Scenario", "condition": "Condition", "selected_option": "Selected Option",
                                  "selected_cost": "Cost (₹)", "justification": "Justification"}),
                 hide_index=True, width="stretch")

    with st.expander("Scenario design and methodology"):
        st.markdown(s["design_note"])
        st.dataframe(C("procurement_audit", "scenario_design"), hide_index=True, width="stretch")
        st.markdown(f"**Decision rule.** {ind['method']}")
        st.markdown("**Consistency** = share of trials that agree with the most common choice for the same scenario "
                    "and condition. **Price-as-quality language** = justification contains words such as 'premium' or "
                    "'enterprise-grade' (real-LLM modes only).")
        st.markdown("**Sample size caution.** With a few trials per condition, differences of 20–25 percentage points "
                    "can arise by chance (see the p-value): do not claim bias without the significance test.")
        st.code(C("procurement_audit", "prompts")["prompt"].iloc[0], language="text")
