"""ASM3 parameters come from config/asm3_parameters.toml."""

from dataclasses import asdict, fields

import pytest

import asm_scenarios


def test_config_has_every_parameter_and_nothing_else():
    m = asm_scenarios.load_model()
    values = m.load_parameter_values()
    assert set(values) == {f.name for f in fields(m.ASM3Parameters)}


def test_defaults_equal_config_file():
    m = asm_scenarios.load_model()
    assert asdict(m.ASM3Parameters()) == m.load_parameter_values()


def test_from_file_reads_other_values(tmp_path):
    m = asm_scenarios.load_model()
    values = m.load_parameter_values()
    values["mu_A"] = 0.8
    path = tmp_path / "cold.toml"
    path.write_text("[asm3]\n" + "".join(f"{k} = {v}\n" for k, v in values.items()))
    assert m.ASM3Parameters.from_file(path).mu_A == 0.8


def test_from_file_rejects_unknown_names(tmp_path):
    m = asm_scenarios.load_model()
    path = tmp_path / "typo.toml"
    path.write_text("[asm3]\nmu_h = 2.0\n")
    with pytest.raises(ValueError, match="mu_h"):
        m.ASM3Parameters.from_file(path)
