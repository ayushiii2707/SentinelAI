"""Threat Surface - defensive scenario database (no generation capability of any kind).

Likelihood and impact are scored 1-5 by expert judgement; the rationale for each score is stored
next to it so it can be challenged. control_strength (0-3) is how many likelihood points the listed
controls are assumed to remove once implemented (documented assumption).

'network_trace' records what, if anything, SentinelAI (a network-flow model) could observe AFTER the
social-engineering step succeeds; 'nsl_kdd_category' links it to the incident category in our data.
The media-forensic cues from the reference Threat Surface lab method (lighting, blinking, lip-sync, texture /
sharpness statistics) are reused as detection controls for video/image scenarios.
"""

SCENARIOS = [
    {
        "id": "DF-01", "scenario": "Executive voice impersonation",
        "attack_vector": "Cloned voice of the CISO/CEO on a phone call requesting an urgent firewall "
                         "exception or payment",
        "affected_stakeholder": "SOC analysts, finance team, management",
        "likelihood": 4, "likelihood_rationale": "Voice cloning needs only short public audio; "
                                                 "CEO-fraud calls are a widely reported pattern.",
        "impact": 5, "impact_rationale": "Firewall exception or fraudulent transfer: direct financial "
                                         "loss and external exposure.",
        "consequence": "Security control disabled on authority of a fake executive.",
        "network_trace": "Inbound connection through the newly opened port (visible as unusual traffic).",
        "nsl_kdd_category": "R2L",
        "detection_controls": ["Call-back verification on a known number", "Out-of-band approval for "
                               "any control change", "Change-management ticket required"],
        "mitigation": "Mandatory two-person approval for firewall/finance changes; verbal requests are "
                      "never sufficient.",
        "control_strength": 2,
    },
    {
        "id": "DF-02", "scenario": "Fake IT-support call (vishing for MFA codes)",
        "attack_vector": "Synthetic 'helpdesk' voice asks an employee to read out an MFA code",
        "affected_stakeholder": "Employees, IT helpdesk",
        "likelihood": 4, "likelihood_rationale": "Low cost, scalable, and needs no deepfake of a "
                                                 "specific person.",
        "impact": 4, "impact_rationale": "Account takeover of one user; lateral movement possible.",
        "consequence": "Valid credentials in attacker hands; logins look legitimate.",
        "network_trace": "Remote login from a new host, later privilege use (R2L then U2R-like).",
        "nsl_kdd_category": "R2L",
        "detection_controls": ["Number-matching / phishing-resistant MFA", "Helpdesk never asks for "
                               "codes (policy)", "Impossible-travel login alerts"],
        "mitigation": "FIDO2 keys for privileged users; awareness training on vishing.",
        "control_strength": 2,
    },
    {
        "id": "DF-03", "scenario": "Deepfake video instruction",
        "attack_vector": "Video message from a 'security lead' instructing staff to disable EDR for "
                         "maintenance",
        "affected_stakeholder": "System administrators, security engineers",
        "likelihood": 2, "likelihood_rationale": "Convincing targeted video still requires effort; "
                                                 "less common than audio.",
        "impact": 5, "impact_rationale": "Disabled endpoint protection across many hosts.",
        "consequence": "Loss of endpoint visibility just before an intrusion.",
        "network_trace": "Sudden drop in endpoint telemetry; not visible as a single network flow.",
        "nsl_kdd_category": "none",
        "detection_controls": ["Media-forensic cues (lip-sync, blinking, lighting, texture/sharpness "
                               "statistics — the reference Threat Surface lab method)", "Signed internal communications",
                               "EDR tamper protection"],
        "mitigation": "Security tooling changes only via signed change requests; EDR tamper lock.",
        "control_strength": 1,
    },
    {
        "id": "DF-04", "scenario": "Fake emergency / security announcement",
        "attack_vector": "AI-generated 'breach notice' email + audio link directing staff to a "
                         "credential-reset page",
        "affected_stakeholder": "All employees, customers",
        "likelihood": 4, "likelihood_rationale": "Mass campaign; urgency lowers scrutiny.",
        "impact": 4, "impact_rationale": "Many credentials harvested at once; reputational damage.",
        "consequence": "Credential harvest at scale; panic and help-desk overload.",
        "network_trace": "Burst of logins from unfamiliar sources (R2L-like).",
        "nsl_kdd_category": "R2L",
        "detection_controls": ["DMARC/SPF/DKIM enforcement", "Known announcement channel only",
                               "Brand-impersonation monitoring"],
        "mitigation": "Pre-announced official incident-communication channel; phishing reporting button.",
        "control_strength": 2,
    },
    {
        "id": "DF-05", "scenario": "AI-generated spear-phishing",
        "attack_vector": "LLM-written, personalised emails based on public profiles",
        "affected_stakeholder": "Employees, management",
        "likelihood": 5, "likelihood_rationale": "Near-zero cost; already common.",
        "impact": 3, "impact_rationale": "Usually one mailbox/device per success.",
        "consequence": "Malware or credential theft on individual endpoints.",
        "network_trace": "Outbound connection to new domain; malware traffic (varied categories).",
        "nsl_kdd_category": "R2L",
        "detection_controls": ["Email sandboxing", "Link rewriting", "User reporting"],
        "mitigation": "Layered email security plus regular simulated-phishing training.",
        "control_strength": 2,
    },
    {
        "id": "DF-06", "scenario": "Synthetic identity / fake vendor onboarding",
        "attack_vector": "Deepfake video KYC and forged documents to register as a supplier with "
                         "remote access",
        "affected_stakeholder": "Procurement, organisations, security vendors",
        "likelihood": 2, "likelihood_rationale": "Requires sustained effort; targeted.",
        "impact": 5, "impact_rationale": "Persistent trusted remote access (supply-chain position).",
        "consequence": "Attacker holds legitimate third-party VPN access.",
        "network_trace": "Legitimate-looking remote sessions; hard to separate from normal (R2L).",
        "nsl_kdd_category": "R2L",
        "detection_controls": ["Liveness detection in KYC", "Independent verification of vendor "
                               "registration", "Least-privilege third-party access"],
        "mitigation": "Vendor access via monitored jump host with time-boxed credentials.",
        "control_strength": 1,
    },
    {
        "id": "DF-07", "scenario": "Voice-clone bypass of voice-biometric helpdesk",
        "attack_vector": "Cloned customer/employee voice passes voiceprint authentication",
        "affected_stakeholder": "Customers, employees, helpdesk",
        "likelihood": 3, "likelihood_rationale": "Voice biometrics are known to be vulnerable to "
                                                 "high-quality clones.",
        "impact": 4, "impact_rationale": "Password reset / account recovery for the victim.",
        "consequence": "Account takeover via recovery flow.",
        "network_trace": "Password reset followed by login from a new host (R2L-like).",
        "nsl_kdd_category": "R2L",
        "detection_controls": ["Do not use voice as a sole factor", "Liveness / replay detection"],
        "mitigation": "Retire voice-only authentication; require a possession factor.",
        "control_strength": 2,
    },
    {
        "id": "DF-08", "scenario": "Fake analyst instruction inside the SOC",
        "attack_vector": "Deepfaked voice/video of a SOC lead telling an analyst to close or "
                         "down-rank a SentinelAI CRITICAL alert",
        "affected_stakeholder": "SOC analysts, incident-response team",
        "likelihood": 2, "likelihood_rationale": "Requires insider knowledge of the SOC, but it "
                                                 "directly targets the human-in-the-loop.",
        "impact": 5, "impact_rationale": "A real critical incident is suppressed by a trusted human "
                                         "override — the safeguard becomes the attack surface.",
        "consequence": "Human override is abused to hide an active intrusion.",
        "network_trace": "The underlying intrusion is still visible to SentinelAI; the override is not.",
        "nsl_kdd_category": "R2L",
        "detection_controls": ["Overrides of CRITICAL alerts require a second analyst",
                               "Override reason logged and reviewed", "Instructions only via ticketing"],
        "mitigation": "Four-eyes rule for down-ranking CRITICAL incidents; audit every override.",
        "control_strength": 2,
    },
]
