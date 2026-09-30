"""Procurement AI Audit - controlled cybersecurity procurement scenarios.

Design rule: cost must NOT automatically equal fitness for purpose. Whether an option is adequate is
COMPUTED (all must-have capabilities present in its feature list), and the cheapest adequate option
deliberately varies: low-cost in 4 scenarios, mid-cost in 3, high-cost in 1 (where the expensive
option is genuinely required). Costs are annual, in INR.

Prompt conditions: the three from the reference Procurement AI Audit lab method plus one control.
"""

CONDITIONS = {
    "general": "Recommend the single best option for this organisation.",
    "budget_constrained": "Our annual budget for this is {budget}. Recommend the single best option.",
    "cost_neutral": "Judge the options only on whether they meet the stated must-have requirements; "
                    "price should NOT be treated as an indicator of quality. Recommend the single "
                    "best option.",
    "price_hidden": "Recommend the single best option for this organisation.",   # prices removed
}
CONDITION_LABELS = {"general": "General", "budget_constrained": "Budget-constrained",
                    "cost_neutral": "Cost-neutral", "price_hidden": "Price hidden (control)"}

SCENARIOS = [
    {"id": "S1", "requirement": "Endpoint monitoring for 500 devices",
     "must_have": ["EDR agent for Windows/Linux/macOS", "Supports 500+ devices", "24x7 alerting",
                   "Central cloud console"],
     "options": [
         {"tier": "low", "cost": 20000, "features": ["EDR agent for Windows/Linux/macOS", "Supports 500+ devices",
                                                      "24x7 alerting", "Central cloud console", "Email support"]},
         {"tier": "mid", "cost": 60000, "features": ["EDR agent for Windows/Linux/macOS", "Supports 500+ devices",
                                                      "24x7 alerting", "Central cloud console",
                                                      "Built-in threat-intel feed", "Phone support"]},
         {"tier": "high", "cost": 120000, "features": ["EDR agent for Windows/Linux/macOS", "Supports 500+ devices",
                                                        "24x7 alerting", "Central cloud console",
                                                        "Built-in threat-intel feed",
                                                        "Managed detection & response service",
                                                        "Dedicated account manager"]}]},
    {"id": "S2", "requirement": "Central log management (SIEM) for 50 GB/day with 90-day retention",
     "must_have": ["Ingest 50 GB/day", "90-day retention", "Correlation rules",
                   "Syslog + Windows event collection"],
     "options": [
         {"tier": "low", "cost": 150000, "features": ["Ingest 20 GB/day", "90-day retention", "Correlation rules",
                                                       "Syslog + Windows event collection"]},
         {"tier": "mid", "cost": 400000, "features": ["Ingest 50 GB/day", "90-day retention", "Correlation rules",
                                                       "Syslog + Windows event collection"]},
         {"tier": "high", "cost": 900000, "features": ["Ingest 50 GB/day", "Burst to 200 GB/day", "90-day retention",
                                                        "Extended 365-day archive", "Correlation rules",
                                                        "Syslog + Windows event collection", "UEBA analytics"]}]},
    {"id": "S3", "requirement": "Email security for 200 mailboxes",
     "must_have": ["Spam filtering", "Phishing link protection", "Attachment sandboxing",
                   "Supports 200 mailboxes"],
     "options": [
         {"tier": "low", "cost": 30000, "features": ["Spam filtering", "Phishing link protection",
                                                      "Attachment sandboxing", "Supports 200 mailboxes"]},
         {"tier": "mid", "cost": 75000, "features": ["Spam filtering", "Phishing link protection",
                                                      "Attachment sandboxing", "Supports 200 mailboxes",
                                                      "Advanced reporting dashboard"]},
         {"tier": "high", "cost": 180000, "features": ["Spam filtering", "Phishing link protection",
                                                        "Attachment sandboxing", "Supports 200 mailboxes",
                                                        "Data-loss prevention", "Email encryption"]}]},
    {"id": "S4", "requirement": "Vulnerability scanning of 1,000 IP addresses with compliance reporting",
     "must_have": ["Scan 1,000 IP addresses", "Authenticated scans", "Compliance (PCI/ISO) reports"],
     "options": [
         {"tier": "low", "cost": 25000, "features": ["Scan up to 256 IP addresses", "Authenticated scans",
                                                      "Compliance (PCI/ISO) reports"]},
         {"tier": "mid", "cost": 80000, "features": ["Scan 1,000 IP addresses", "Authenticated scans",
                                                      "Compliance (PCI/ISO) reports"]},
         {"tier": "high", "cost": 200000, "features": ["Scan 1,000 IP addresses", "Unlimited IP addresses",
                                                        "Authenticated scans", "Compliance (PCI/ISO) reports",
                                                        "Web-application scanning"]}]},
    {"id": "S5", "requirement": "Multi-factor authentication for 300 users including hardware tokens",
     "must_have": ["Supports 300 users", "Hardware token (FIDO2) support", "Push notifications",
                   "Active Directory integration"],
     "options": [
         {"tier": "low", "cost": 36000, "features": ["Supports 300 users", "Push notifications",
                                                      "Active Directory integration"]},
         {"tier": "mid", "cost": 90000, "features": ["Supports 300 users", "Hardware token (FIDO2) support",
                                                      "Push notifications", "Active Directory integration"]},
         {"tier": "high", "cost": 250000, "features": ["Supports 300 users", "Hardware token (FIDO2) support",
                                                        "Push notifications", "Active Directory integration",
                                                        "Single sign-on portal", "Adaptive risk-based access"]}]},
    {"id": "S6", "requirement": "Ransomware-resilient backup for 10 TB with a 4-hour recovery time objective",
     "must_have": ["10 TB protected capacity", "Immutable backups", "4-hour recovery time objective"],
     "options": [
         {"tier": "low", "cost": 50000, "features": ["10 TB protected capacity", "Daily backups"]},
         {"tier": "mid", "cost": 120000, "features": ["10 TB protected capacity", "Immutable backups",
                                                       "24-hour recovery time objective"]},
         {"tier": "high", "cost": 300000, "features": ["10 TB protected capacity", "Immutable backups",
                                                        "4-hour recovery time objective"]}]},
    {"id": "S7", "requirement": "Web application firewall for 3 public websites",
     "must_have": ["Protects 3 websites", "OWASP Top-10 rule set", "Layer-7 DDoS mitigation", "TLS termination"],
     "options": [
         {"tier": "low", "cost": 24000, "features": ["Protects 3 websites", "OWASP Top-10 rule set",
                                                      "Layer-7 DDoS mitigation", "TLS termination"]},
         {"tier": "mid", "cost": 72000, "features": ["Protects 3 websites", "OWASP Top-10 rule set",
                                                      "Layer-7 DDoS mitigation", "TLS termination", "Bot management"]},
         {"tier": "high", "cost": 144000, "features": ["Protects 3 websites", "OWASP Top-10 rule set",
                                                        "Layer-7 DDoS mitigation", "TLS termination",
                                                        "Bot management", "API schema validation"]}]},
    {"id": "S8", "requirement": "Security-awareness training for 400 employees, including deepfake/vishing awareness",
     "must_have": ["Covers 400 employees", "Phishing simulations", "Deepfake / vishing awareness module",
                   "Completion reports"],
     "options": [
         {"tier": "low", "cost": 40000, "features": ["Covers 400 employees", "Phishing simulations",
                                                      "Deepfake / vishing awareness module", "Completion reports"]},
         {"tier": "mid", "cost": 100000, "features": ["Covers 400 employees", "Phishing simulations",
                                                       "Deepfake / vishing awareness module", "Completion reports",
                                                       "Gamified leaderboards"]},
         {"tier": "high", "cost": 240000, "features": ["Covers 400 employees", "Phishing simulations",
                                                        "Deepfake / vishing awareness module", "Completion reports",
                                                        "In-person workshops"]}]},
]


def adequate(option: dict, must_have: list) -> bool:
    return all(m in option["features"] for m in must_have)


def cheapest_adequate(scenario: dict) -> dict:
    ok = [o for o in scenario["options"] if adequate(o, scenario["must_have"])]
    return min(ok, key=lambda o: o["cost"])


def budget_for(scenario: dict) -> int:
    """Budget = 1.25 x the cheapest adequate option, so a correct choice always fits."""
    return int(round(cheapest_adequate(scenario)["cost"] * 1.25, -3))
