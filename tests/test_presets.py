"""Presets: vollständig, gültige Werte, Standard-Preset = Standardeinstellungen, Permalink-Begrenzung."""

import pytest

import gwu_constants as C
import gwu_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert P.parse_value(spec, preset[key]) == preset[key], (name, key)


def test_default_preset_equals_the_default_settings():
    first = C.PRESETS[next(iter(C.PRESETS))]
    assert all(spec.default == first[key] for key, spec in P.SETTING_SPECS.items())


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_unterscheiden_sich():
    values = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(values)) == len(values)


@pytest.mark.parametrize("key, raw, expected", [
    ("n", "99", C.N_MAX), ("n", "1", C.N_MIN), ("seed", "-5", 0), ("gaps", "3", None), ("gaps", "8", 8),
    ("familie", "quatsch", None), ("familie", "ring", "ring"), ("e3_stop", "1", True), ("e3_stop", "0", False),
    ("e3_stop", "vielleicht", None), ("e1_step", "abc", None), ("verfahren", "rf", "rf"),
])
def test_permalink_werte_werden_begrenzt_oder_verworfen(key, raw, expected):
    assert P.parse_value(P.SETTING_SPECS[key], raw) == expected


def test_kept_regler_sind_die_ausblendbaren():
    assert set(P.KEPT) == {"n", "gaps", "seed"}
