"""Run the complete SentinelAI audit: build the system, run all seven audit modules, write the report.

Execution order follows data dependencies (not the numbering):
  system build -> Data Integrity -> Fairness & XAI -> Drift Monitor -> Threat Surface -> Procurement AI Audit -> Risk & Impact -> Ethics Scorecard -> final report
Risk & Impact scores risk likelihoods from the data, fairness, threat, procurement and drift audits, and Ethics Scorecard grades ethics evidence from all of them,
so they run last. Usage:  python run_all_experiments.py
"""
import sys
import time
import traceback
import warnings

warnings.filterwarnings("ignore")

from core import report_generator  # noqa: E402
from core.model import build_system  # noqa: E402
from audit.ethics_scorecard import results as exp1  # noqa: E402
from audit.data_integrity import results as exp2  # noqa: E402
from audit.threat_surface import results as exp3  # noqa: E402
from audit.procurement_audit import results as exp4  # noqa: E402
from audit.fairness_xai import results as exp5  # noqa: E402
from audit.risk_impact import results as exp6  # noqa: E402
from audit.drift_monitor import results as exp7  # noqa: E402

STEPS = [
    ("Data Integrity", exp2.run),
    ("Fairness & Explainability", exp5.run),
    ("Drift Monitor", exp7.run),
    ("Threat Surface", exp3.run),
    ("Procurement AI Audit", exp4.run),
    ("Risk & Impact", exp6.run),
    ("Ethics Scorecard", exp1.run),
]


def main() -> int:
    t0 = time.time()
    print("SENTINELAI — Responsible AI audit pipeline\n")
    print("[0/7] Building system (data + model) ...", flush=True)
    system = build_system()
    for i, (name, fn) in enumerate(STEPS, 1):
        label = f"[{i}/7] {name} "
        print(label.ljust(38, "."), end=" ", flush=True)
        try:
            t = time.time()
            fn(system)
            print(f"COMPLETE ({time.time() - t:.1f}s)")
        except Exception:
            print("FAILED")
            traceback.print_exc()
            return 1
    print("Final audit report ".ljust(38, "."), end=" ", flush=True)
    rep = report_generator.generate()
    print("COMPLETE")
    print(f"\nAll audit layers completed successfully in {time.time() - t0:.0f}s.")
    print(f"Deployment status: {rep['16_deployment_recommendation']['status']}")
    print("Launch the dashboard with:  streamlit run app.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
