# CLAUDE.md — ASM_Modeling

Study project: an ASM3 activated-sludge simulator for multi-zone WWTPs. For learning only, not for plant design.

## Stack

- Python 3.12 (CI). Model: `advanced-wwtp-simulator.py` (numpy; imports scipy and matplotlib at the top, so both must be installed even though the simulation uses neither).
- The file name has hyphens, so it cannot be imported with `import`. Load it with `asm_scenarios.load_model()`.
- Explicit Euler integration in `MultiReactorWWTP.simulate()` (dt 0.01 d by default), states clipped at 0 every step. `scipy.integrate.odeint` is imported but not used.
- Not Python, not tested: `asm3-simulator.tsx` (React version, has temperature correction), `wwtp-web-dashboard.html`, shell scripts, `scada-integration.py` (optional SCADA libraries), guides `*.md` and the setup PDF.

## Commands

Run from the repo root.

| Task | Command |
|---|---|
| Install | `conda env update --file environment.yml --name base` (CI) or `pip install numpy scipy matplotlib pytest flake8` |
| Interactive simulator | `python advanced-wwtp-simulator.py` (menu; 7 → preset, 4 → run) |
| Standard scenarios, no menu | `python scripts/run_sim.py [normal\|shock\|low_temp\|all] [--json]` |
| All tests | `pytest` |
| Characterization tests only | `pytest tests/test_characterization.py` |
| Regenerate golden files (only for an intended model change) | `UPDATE_GOLDEN=1 pytest tests/test_characterization.py`, then read the diff of `tests/golden/*.json` |
| Lint (CI gate) | `flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics` or `ruff check .` |

## Files

- `config/asm3_parameters.toml`: ASM3 kinetic and stoichiometric constants (20 °C). `ASM3Parameters()` reads its defaults from here; `ASM3Parameters.from_file(path)` reads another file.
- `advanced-wwtp-simulator.py`: `ASM3Parameters`, `ReactorZone`, `MultiReactorWWTP` (rates, derivatives, simulate, effluent metrics), `InteractiveSimulator` (menu, presets, plots, CSV/JSON export into the current folder).
- `asm_scenarios.py`: the three standard scenarios used by tests. Builds plants with the model's own classes; changes nothing in the model.
- `tests/test_characterization.py`, `tests/golden/*.json`: pinned outputs.

## Rules

- **Do not change model code without the characterization tests green before and after.** A change that moves a golden value is a model change: say so in the PR and regenerate the golden files in the same PR.
- Work on a branch (`claude/<topic>`), never on `main`. Open a PR; CI must be green.
- Read the diff before accepting it. Before merging, leave at least one review comment on GitHub (a question, a requested change, or the tests you ran). PRs over 300 lines are not merged in the session that created them.
- Do not commit simulator output (`wwtp_results_*.png`, `wwtp_data_*.csv`, `wwtp_config_*.json`).

## Claude Code automation

- `/run-sim [scenario]`: runs `scripts/run_sim.py` and summarizes the effluent (`.claude/commands/run-sim.md`).
- `sim-reviewer` subagent: read-only review of units, mass balance and edge cases (`.claude/agents/sim-reviewer.md`).
- PostToolUse hook: after every Edit/Write of a `.py`, `.toml` or `.json` file, runs `ruff check .` and `pytest -q -x`;
  exits 2 on failure so Claude must fix it. Runs are logged to `.claude/hooks/hook.log` (not committed).
- Lint rules live in `ruff.toml` (same set as the CI flake8 gate).

## Domain notes

- State vector order (11): `S_S, X_S, X_I, S_I, X_STO, X_H, X_A, S_NH, S_NO, S_ALK, S_O2`. COD in g/m³ (= mg/L), N in g N/m³, alkalinity in mol/m³, DO in mg/L.
- Rate constants are per day. `flow_rate` is entered in m³/h; `volume` in m³; time in days.
- Effluent metrics come from the last zone with 98 % settling of particulates: Total COD, Soluble COD, NH4-N, NO3-N, Total N, TSS (= 0.75 × particulate COD), COD and N removal (%), MLSS.
- The model has **no BOD or nBOD output** and **no temperature input**. The 10 °C scenario corrects `mu_H, q_fe, b_H, mu_A, b_A, k_h` by θ = 1.07 per °C (same as `asm3-simulator.tsx`).
- DO is held at each zone's setpoint (no aeration model).

### Standard scenarios

All: preset 2 (MLE): Anoxic 400 m³ (DO 0.2) + Aerobic 1000 m³ (DO 2.0), internal recycle 3.0 × Q, Q = 100 m³/h; influent S_S 400, X_S 100, X_I 50, S_I 30, S_NH 40, S_NO 0, S_ALK 5; start state from `run_simulation_interactive()`; dt 0.01 d.

| Scenario | What changes | Runs for |
|---|---|---|
| normal | nothing | 30 d |
| shock | after 30 d normal, S_S, X_S, S_NH × 2 | +1 d |
| low_temp | 6 rate constants corrected to 10 °C | 30 d |

## Known issues

Add confirmed model issues here (from review or the reviewer subagent), with the test that shows each one.
