"""Deterministic golden-dataset regression harness."""

import json
from pathlib import Path

from incident_triage_agent.tools import assess_incident


def main() -> int:
    cases = json.loads(Path("evals/golden_incidents.json").read_text())
    failures: list[str] = []
    for case in cases:
        result = assess_incident(**case["input"])
        if result["status"] != case["expected_status"]:
            failures.append(case["name"])
    if failures:
        print(json.dumps({"status": "failed", "cases": failures}))
        return 1
    print(json.dumps({"status": "passed", "cases": len(cases)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
