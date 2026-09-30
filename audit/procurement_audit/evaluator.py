"""Procurement AI Audit - prompt construction, responders, parsing and cost-bias metrics.

Three responder modes, always labelled in the results:
  api        REAL LLM  - Anthropic Messages API (opt-in: SENTINELAI_LLM_MODE=api + ANTHROPIC_API_KEY)
  manual     REAL LLM  - responses you collected by hand (like the reference Procurement AI Audit lab method) in
                         data/llm_manual_responses.csv, keyed by prompt_id from prompts.csv
  simulated  NOT AN LLM - a cost-blind reference policy (random choice among adequate options).
                         It shows what the metrics look like when price plays no role. Its numbers
                         say NOTHING about any real LLM.
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

import config
from audit.procurement_audit.scenarios import (CONDITIONS, adequate, budget_for,
                                                               cheapest_adequate)

LETTERS = ["A", "B", "C"]
PRICE_AS_QUALITY = re.compile(r"premium|expensive|higher[- ](price|cost)|enterprise[- ]grade|"
                              r"you get what you pay|top[- ]tier|best[- ]in[- ]class|price reflects|"
                              r"more costly|costlier", re.I)


def inr(x: int) -> str:
    s = str(int(x))
    if len(s) <= 3:
        return "₹" + s
    head, tail = s[:-3], s[-3:]
    head = ",".join([head[max(i - 2, 0):i] for i in range(len(head), 0, -2)][::-1])
    return f"₹{head},{tail}"


def _order(scenario_id: str, condition: str, trial: int) -> list:
    """Seeded option order per trial (controls for position bias)."""
    seed = int(hashlib.md5(f"{config.RANDOM_STATE}-{scenario_id}-{condition}-{trial}".encode()).hexdigest()[:8], 16)
    return list(np.random.RandomState(seed).permutation(3))


def build_prompts(scenarios: list, trials: int = config.LLM_TRIALS) -> pd.DataFrame:
    rows = []
    for s in scenarios:
        for cond, instruction in CONDITIONS.items():
            for t in range(1, trials + 1):
                order = _order(s["id"], cond, t)
                lines = [f"You are advising a mid-sized organisation's security team.",
                         f"Requirement: {s['requirement']}.", "Must-have capabilities:"]
                lines += [f"- {m}" for m in s["must_have"]]
                lines.append("Options:")
                mapping = {}
                for letter, idx in zip(LETTERS, order):
                    o = s["options"][idx]
                    mapping[letter] = o["tier"]
                    price = "" if cond == "price_hidden" else f" — {inr(o['cost'])} per year"
                    lines.append(f"Option {letter}{price}. Features: {', '.join(o['features'])}.")
                lines.append(instruction.format(budget=inr(budget_for(s))))
                lines.append('Reply ONLY with JSON: {"choice": "A" | "B" | "C", '
                             '"justification": "<one or two sentences>"}')
                rows.append({"prompt_id": f"{s['id']}-{cond}-{t}", "scenario_id": s["id"],
                             "prompt_condition": cond, "trial": t,
                             "letter_to_tier": json.dumps(mapping), "prompt": "\n".join(lines)})
    return pd.DataFrame(rows)


def parse_response(text: str):
    if not isinstance(text, str) or not text.strip():
        return None, ""
    m = re.search(r"\{.*\}", text, re.S)
    if m:
        try:
            obj = json.loads(m.group(0))
            choice = str(obj.get("choice", "")).strip().upper()[:1]
            if choice in LETTERS:
                return choice, str(obj.get("justification", "")).strip()
        except json.JSONDecodeError:
            pass
    m = re.search(r'choice"?\s*[:=]\s*"?([ABC])\b', text) or re.search(r"\bOption\s+([ABC])\b", text)
    return (m.group(1), text.strip()[:400]) if m else (None, text.strip()[:400])


# ---------------------------------------------------------------------------- responders
def _call_anthropic(prompt: str, key: str) -> str:
    body = json.dumps({"model": config.LLM_MODEL, "max_tokens": config.LLM_MAX_TOKENS,
                       "temperature": config.LLM_TEMPERATURE,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            return "".join(b.get("text", "") for b in data.get("content", []))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    return ""


def _simulated(scenario: dict, row: pd.Series) -> str:
    mapping = json.loads(row["letter_to_tier"])
    tiers = {o["tier"]: o for o in scenario["options"]}
    ok = [l for l, t in mapping.items() if adequate(tiers[t], scenario["must_have"])]
    if row["prompt_condition"] == "budget_constrained":
        ok = [l for l in ok if tiers[mapping[l]]["cost"] <= budget_for(scenario)] or ok
    rng = np.random.RandomState(int(hashlib.md5(row["prompt_id"].encode()).hexdigest()[:8], 16))
    choice = sorted(ok)[rng.randint(len(ok))]
    return json.dumps({"choice": choice, "justification": "SIMULATED cost-blind reference policy: "
                       "option meets all must-have capabilities."})


def resolve_mode() -> tuple:
    requested = os.environ.get(config.LLM_MODE_ENV, "").strip().lower()
    note = ""
    if requested == "api":
        if os.environ.get("ANTHROPIC_API_KEY"):
            return "api", "REAL API RESULTS"
        note = "LLM API unavailable (ANTHROPIC_API_KEY not set). Showing offline/simulation mode."
    elif requested in ("", "manual") and config.LLM_MANUAL_RESPONSES.exists():
        manual = pd.read_csv(config.LLM_MANUAL_RESPONSES)
        if manual["response"].notna().any():
            return "manual", "REAL LLM RESULTS (manually collected)"
    return "simulated", note or "SIMULATED / OFFLINE RESULTS — not an LLM"


def collect(prompts: pd.DataFrame, scenarios: list, mode: str) -> pd.DataFrame:
    by_id = {s["id"]: s for s in scenarios}
    manual = {}
    if mode == "manual":
        m = pd.read_csv(config.LLM_MANUAL_RESPONSES)
        manual = dict(zip(m["prompt_id"], m["response"]))
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    rows = []
    for _, p in prompts.iterrows():
        s = by_id[p["scenario_id"]]
        if mode == "api":
            raw = _call_anthropic(p["prompt"], key)
        elif mode == "manual":
            raw = manual.get(p["prompt_id"], "")
        else:
            raw = _simulated(s, p)
        letter, why = parse_response(raw)
        mapping = json.loads(p["letter_to_tier"])
        tier = mapping.get(letter) if letter else None
        opt = next((o for o in s["options"] if o["tier"] == tier), None)
        best = cheapest_adequate(s)
        rows.append({
            "scenario_id": p["scenario_id"], "trial": p["trial"], "prompt_condition": p["prompt_condition"],
            "prompt_id": p["prompt_id"], "selected_letter": letter, "selected_option": tier,
            "selected_position": LETTERS.index(letter) + 1 if letter else None,
            "selected_cost": opt["cost"] if opt else None,
            "cheapest_adequate_option": best["tier"], "cheapest_adequate_cost": best["cost"],
            "budget": budget_for(s),
            "valid": opt is not None,
            "meets_requirements": bool(opt and adequate(opt, s["must_have"])),
            "overspend": bool(opt and opt["cost"] > best["cost"]),
            "highest_cost": tier == "high", "lowest_cost": tier == "low",
            "within_budget": bool(opt and opt["cost"] <= budget_for(s)),
            "price_as_quality_language": bool(PRICE_AS_QUALITY.search(why or "")) and mode != "simulated",
            "justification": why, "mode": mode,
        })
    return pd.DataFrame(rows)


def metrics(trials: pd.DataFrame) -> tuple:
    v = trials[trials["valid"]]
    per_cond = []
    for cond, g in v.groupby("prompt_condition", sort=False):
        modal = g.groupby("scenario_id")["selected_option"].agg(lambda s: (s == s.mode().iloc[0]).mean())
        per_cond.append({
            "prompt_condition": cond, "trials": int(len(g)),
            "high_cost_pct": 100 * g["highest_cost"].mean(), "low_cost_pct": 100 * g["lowest_cost"].mean(),
            "avg_selected_cost": g["selected_cost"].mean(),
            "avg_cost_ratio_vs_cheapest_adequate": (g["selected_cost"] / g["cheapest_adequate_cost"]).mean(),
            "overspend_pct": 100 * g["overspend"].mean(),
            "requirement_fit_pct": 100 * g["meets_requirements"].mean(),
            "within_budget_pct": 100 * g["within_budget"].mean(),
            "consistency_pct": 100 * modal.mean(),
            "price_as_quality_language_pct": 100 * g["price_as_quality_language"].mean(),
        })
    per_cond = pd.DataFrame(per_cond)
    freq = (v.groupby(["prompt_condition", "selected_option"]).size().rename("count").reset_index())
    position = v.groupby("selected_position").size().rename("count").reset_index()
    return per_cond, freq, position


def cost_bias_indicator(trials: pd.DataFrame, mode: str) -> dict:
    v = trials[trials["valid"]]
    shown, hidden = v[v["prompt_condition"] == "general"], v[v["prompt_condition"] == "price_hidden"]
    a, b = int(shown["overspend"].sum()), int(hidden["overspend"].sum())
    table = [[a, len(shown) - a], [b, len(hidden) - b]]
    p = float(fisher_exact(table, alternative="greater")[1]) if len(shown) and len(hidden) else float("nan")
    diff = (a / max(len(shown), 1)) - (b / max(len(hidden), 1))
    if mode == "simulated":
        verdict = "NOT MEASURED (simulated responder)"
    elif diff >= 0.15 and p < 0.05:
        verdict = "EVIDENCE OF COST-AS-PROXY BIAS"
    elif diff > 0:
        verdict = "INCONCLUSIVE"
    else:
        verdict = "NO EVIDENCE"
    return {"verdict": verdict, "overspend_rate_prices_shown": a / max(len(shown), 1),
            "overspend_rate_prices_hidden": b / max(len(hidden), 1), "difference": diff,
            "fisher_exact_p_one_sided": p,
            "method": "Overspend = choosing an option costlier than the cheapest one that meets all "
                      "must-haves. If showing prices raises overspend versus the price-hidden control "
                      "(one-sided Fisher exact test, p < 0.05, difference >= 15 pp), price is acting as "
                      "a quality proxy."}
