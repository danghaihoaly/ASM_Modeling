#!/usr/bin/env python3
"""Run the standard scenarios without the interactive menu.

    python scripts/run_sim.py              # all three, as a table
    python scripts/run_sim.py shock        # one scenario
    python scripts/run_sim.py all --json   # machine-readable
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import asm_scenarios  # noqa: E402

UNITS = {"COD Removal (%)": "%", "N Removal (%)": "%"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenario", nargs="?", default="all", choices=asm_scenarios.SCENARIOS + ["all"])
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)

    names = asm_scenarios.SCENARIOS if args.scenario == "all" else [args.scenario]
    results = [asm_scenarios.summarize(name) for name in names]

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    metrics = list(results[0]["metrics"])
    print(f"{'Effluent':<18}" + "".join(f"{r['scenario']:>12}" for r in results) + "  unit")
    for key in metrics:
        row = "".join(f"{r['metrics'][key]:>12.3f}" for r in results)
        print(f"{key:<18}{row}  {UNITS.get(key, 'g/m3')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
