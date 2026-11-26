"""Ausblendbare Regler (Kunden n, Lückenoptionen, Zufalls-Seed) behalten ihren Wert, wenn sie verschwinden und wieder
erscheinen; ein Preset setzt auch einen gerade ausgeblendeten Regler."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import gwu_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    return at


def metric(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_n_und_seed_bleiben_ueber_den_fuenferring_hinweg_erhalten():
    at = app()
    at.slider(key="n").set_value(9).run()
    at.number_input(key="seed").set_value(5).run()
    first = metric(ok(at), "billigste Auswahl")
    at.selectbox(key="familie").set_value("ring").run()
    ok(at)
    assert not [s for s in at.slider if s.key == "n"] and not at.number_input
    assert metric(at, "billigste Auswahl") == "21"
    at.selectbox(key="familie").set_value("touren").run()
    ok(at)
    assert at.slider(key="n").value == 9 and at.number_input(key="seed").value == 5
    assert metric(at, "billigste Auswahl") == first


def test_lueckenregler_behaelt_seinen_wert():
    at = app()
    at.selectbox(key="familie").set_value("luecke").run()
    at.select_slider(key="gaps").set_value(8).run()
    at.selectbox(key="familie").set_value("intervalle").run()
    ok(at)
    assert not at.select_slider
    at.selectbox(key="familie").set_value("luecke").run()
    assert ok(at).select_slider(key="gaps").value == 8


def test_preset_setzt_auch_ausgeblendete_regler():
    at = app()
    at.slider(key="n").set_value(7).run()
    at.sidebar.button(key="preset_Fünferring (Handbeispiel)").click().run()
    ok(at)
    at.selectbox(key="familie").set_value("touren").run()
    assert ok(at).slider(key="n").value == C.PRESETS["Fünferring (Handbeispiel)"]["n"]


def test_zufalls_seed_knopf_aendert_den_seed():
    at = app()
    before = at.number_input(key="seed").value
    for _ in range(3):
        at.button(key="seed_button").click().run()
        ok(at)
        if at.number_input(key="seed").value != before:
            break
    assert at.number_input(key="seed").value != before
