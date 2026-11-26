"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus SETTING_SPECS mit dem Preset). Die Regler
stehen bei der Instanz und bei den Experimenten; der Test unten stellt sicher, dass wirklich jeder in SETTING_SPECS steht
und dass seine Änderung die Markierung aufhebt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gwu_constants as C
import gwu_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
DEFAULT = next(iter(C.PRESETS))


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} wird nicht gezeichnet")


def _anderer_wert(key, regler):
    spec = P.SETTING_SPECS[key]
    if key == "gaps":
        return 8 if regler.value != 8 else 4
    if spec.caster is not str and spec.lo is not None:
        if key == "e1_step":
            return 2
        if key == "seed":
            return regler.value + 1
        return spec.lo if regler.value != spec.lo else spec.hi
    if key == "e3_stop":
        return not regler.value
    return next(c for c in spec.choices if c != regler.value)


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert [name for name, typ in _typen(_app()).items() if typ == "primary"] == [DEFAULT]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_gezeichnete_regler_steht_in_setting_specs():
    seen = set()
    at = _app()
    for family in ("touren", "luecke"):
        at.selectbox(key="familie").set_value(family).run()
        seen |= {w.key for art in REGLER_ARTEN for w in getattr(at, art) if w.key}
    assert seen == set(P.SETTING_SPECS), seen ^ set(P.SETTING_SPECS)


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    start = DEFAULT
    if state_key == "gaps":
        start = "Intervalle mit einer Lücke"
        at.sidebar.button(key=f"preset_{start}").click().run()
    regler = _regler(at, state_key)
    regler.set_value(_anderer_wert(state_key, regler)).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "primary" not in _typen(at).values(), state_key
    at.sidebar.button(key=f"preset_{start}").click().run()
    assert _typen(at)[start] == "primary"
