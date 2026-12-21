"""Standard scenarios for advanced-wwtp-simulator.py.

The model file has a hyphen in its name, so it cannot be imported with a plain
``import``. ``load_model()`` loads it by path. Nothing here changes the model:
each scenario only builds a plant with the model's own classes and runs it.

Scenarios (all use preset 2, MLE: Anoxic 400 m3 + Aerobic 1000 m3, MLR 3.0):
- normal:   default influent from load_preset(), 30 days, dt 0.01 d.
- shock:    normal for 30 days, then S_S, X_S and S_NH doubled for 1 day.
- low_temp: normal, but the 6 rate constants corrected to 10 degC with
            theta = 1.07, the same correction asm3-simulator.tsx uses.
            The Python model has no temperature input of its own.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
from dataclasses import replace
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent
MODEL_PATH = REPO_ROOT / "advanced-wwtp-simulator.py"

STATE_NAMES = ["S_S", "X_S", "X_I", "S_I", "X_STO", "X_H", "X_A", "S_NH", "S_NO", "S_ALK", "S_O2"]

# Same values as InteractiveSimulator.load_preset()
DEFAULT_INFLUENT = {"S_S": 400, "X_S": 100, "X_I": 50, "S_I": 30, "S_NH": 40, "S_NO": 0, "S_ALK": 5}

DURATION_DAYS = 30.0
DT_DAYS = 0.01
SHOCK_FACTOR = 2.0
SHOCK_DAYS = 1.0
LOW_TEMP_C = 10.0
THETA = 1.07
TEMP_CORRECTED = ["mu_H", "q_fe", "b_H", "mu_A", "b_A", "k_h"]  # as in asm3-simulator.tsx

SCENARIOS = ["normal", "shock", "low_temp"]

_model = None


def load_model():
    """Load advanced-wwtp-simulator.py as a module (cached)."""
    global _model
    if _model is None:
        os.environ.setdefault("MPLBACKEND", "Agg")
        spec = importlib.util.spec_from_file_location("wwtp_sim", MODEL_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _model = module
    return _model


def initial_states(plant):
    """Same start state as InteractiveSimulator.run_simulation_interactive()."""
    return [
        np.array([2, 80, 1000, 30, 30, 2000, 100, 1, 8, 3.5, zone.do_setpoint], dtype=float)
        for zone in plant.zones
    ]


def build_mle_plant(params=None):
    m = load_model()
    with contextlib.redirect_stdout(io.StringIO()):
        plant = m.MultiReactorWWTP(params or m.ASM3Parameters())
        plant.flow_rate = 100.0
        plant.add_zone(m.ReactorZone("Anoxic", 400, 0.2, "anoxic"))
        plant.add_zone(m.ReactorZone("Aerobic", 1000, 2.0, "aerobic"))
        plant.add_recycle_stream("MLR", 1, 0, 3.0)
    plant.set_influent(DEFAULT_INFLUENT)
    return plant


def low_temp_params(temp_c=LOW_TEMP_C, theta=THETA):
    m = load_model()
    base = m.ASM3Parameters()
    factor = theta ** (temp_c - 20.0)
    return replace(base, **{name: getattr(base, name) * factor for name in TEMP_CORRECTED})


def _simulate(plant, states, days):
    with contextlib.redirect_stdout(io.StringIO()):
        _, history = plant.simulate(states, (0, days), DT_DAYS)
    return history[-1]


def run_scenario(name):
    """Run one scenario. Returns (plant, final_states)."""
    if name == "normal":
        plant = build_mle_plant()
        final = _simulate(plant, initial_states(plant), DURATION_DAYS)
    elif name == "shock":
        plant = build_mle_plant()
        steady = _simulate(plant, initial_states(plant), DURATION_DAYS)
        shocked = dict(DEFAULT_INFLUENT)
        for key in ("S_S", "X_S", "S_NH"):
            shocked[key] = DEFAULT_INFLUENT[key] * SHOCK_FACTOR
        plant.set_influent(shocked)
        final = _simulate(plant, [s.copy() for s in steady], SHOCK_DAYS)
    elif name == "low_temp":
        plant = build_mle_plant(low_temp_params())
        final = _simulate(plant, initial_states(plant), DURATION_DAYS)
    else:
        raise ValueError(f"unknown scenario: {name!r} (choose from {SCENARIOS})")
    return plant, final


def summarize(name):
    """Effluent metrics plus the final state of every zone, as plain floats."""
    plant, final = run_scenario(name)
    metrics = {k: float(v) for k, v in plant.get_performance_metrics(final).items()}
    zones = {
        zone.name: {var: float(val) for var, val in zip(STATE_NAMES, final[i])}
        for i, zone in enumerate(plant.zones)
    }
    return {"scenario": name, "metrics": metrics, "zones": zones}
