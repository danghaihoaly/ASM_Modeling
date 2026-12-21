"""Characterization tests: pin what advanced-wwtp-simulator.py outputs today.

These tests say nothing about whether the numbers are right. They only catch
changes. If a change to the model is intended, regenerate the golden files:

    UPDATE_GOLDEN=1 pytest tests/test_characterization.py

then read the diff of tests/golden/*.json before committing it.
"""

import json
import math
import os
from pathlib import Path

import pytest

import asm_scenarios

GOLDEN_DIR = Path(__file__).parent / "golden"
RTOL = 1e-6
ATOL = 1e-9


def _flatten(summary):
    out = {f"metrics.{k}": v for k, v in summary["metrics"].items()}
    for zone, values in summary["zones"].items():
        out.update({f"{zone}.{var}": v for var, v in values.items()})
    return out


@pytest.mark.parametrize("scenario", asm_scenarios.SCENARIOS)
def test_scenario_matches_golden(scenario):
    summary = asm_scenarios.summarize(scenario)
    golden_file = GOLDEN_DIR / f"{scenario}.json"

    if os.environ.get("UPDATE_GOLDEN") == "1":
        GOLDEN_DIR.mkdir(exist_ok=True)
        golden_file.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
        pytest.skip(f"wrote {golden_file.name}")

    golden = _flatten(json.loads(golden_file.read_text()))
    actual = _flatten(summary)

    assert actual.keys() == golden.keys()
    changed = {
        key: (golden[key], actual[key])
        for key in golden
        if not math.isclose(actual[key], golden[key], rel_tol=RTOL, abs_tol=ATOL)
    }
    assert not changed, f"{scenario}: values changed (golden, actual): {changed}"


def test_scenarios_differ_from_normal():
    """Guard against a scenario silently running the normal case."""
    normal = asm_scenarios.summarize("normal")["metrics"]
    for name in ("shock", "low_temp"):
        other = asm_scenarios.summarize(name)["metrics"]
        assert other["NH4-N"] != pytest.approx(normal["NH4-N"], rel=1e-3), name


def test_low_temp_slows_rates():
    p = asm_scenarios.low_temp_params()
    base = asm_scenarios.load_model().ASM3Parameters()
    for name in asm_scenarios.TEMP_CORRECTED:
        assert getattr(p, name) < getattr(base, name)
    assert p.K_S == base.K_S  # half-saturation constants are not corrected
