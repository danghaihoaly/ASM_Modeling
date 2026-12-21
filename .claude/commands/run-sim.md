---
description: Run the ASM3 simulator scenarios and summarize the effluent
argument-hint: "[normal|shock|low_temp|all]"
allowed-tools: Bash(python scripts/run_sim.py:*), Bash(python3 scripts/run_sim.py:*), Read
---

Run the standard scenarios of this repo and report the result.

1. Run `python scripts/run_sim.py ${ARGUMENTS:-all} --json`. Do not edit any file.
2. Summarize in at most 8 lines:
   - effluent Total COD, NH4-N, NO3-N, Total N and TSS for each scenario run (g/m³), and COD / N removal (%);
   - how shock and low_temp differ from normal, if they were run;
   - any value that looks physically odd (negative, exactly 0 where it should not be, removal over 100 %),
     marked as "looks odd", not as a conclusion.
3. Remind me that these numbers are pinned in `tests/golden/*.json`: if they differ from the golden files,
   run `pytest tests/test_characterization.py` and say which values moved.

Scenario definitions are in `asm_scenarios.py` and the "Standard scenarios" table in CLAUDE.md.
