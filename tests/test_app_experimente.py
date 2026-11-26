"""AppTest je Experiment: jede Familie, jedes Verfahren, jede Schranke und jeder Zustand in Experiment 1, jede Strategie
in Experiment 3, jede Schranke, Reihenfolge und jeder Start in Experiment 4, PDF und Eckfälle der Regler."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gwu_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    return ok(at)


def ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    errors = [e.value for e in at.error]
    assert not errors, errors
    return at


def metric(at, label):
    return next(m.value for m in at.metric if m.label == label)


def texts(at):
    return " ".join(str(el.value) for kind in ("markdown", "info", "success", "warning", "caption") for el in at.get(kind))


@pytest.mark.parametrize("family", list(C.FAMILY_LABELS))
def test_jede_familie(family):
    at = app()
    at.selectbox(key="familie").set_value(family).run()
    ok(at)
    assert metric(at, "billigste Auswahl") != "–"


@pytest.mark.parametrize("method", list(C.METHODS))
def test_jedes_verfahren_in_der_hauptansicht(method):
    at = app()
    at.selectbox(key="verfahren").set_value(method).run()
    ok(at)
    assert int(metric(at, "gelöste LPs").replace(" ", "")) >= 0


def test_fuenferring_hauptansicht():
    at = app()
    at.sidebar.button(key="preset_Fünferring (Handbeispiel)").click().run()
    ok(at)
    assert metric(at, "billigste Auswahl") == "21" and metric(at, "LP-Wert der Wurzel") == "20"


@pytest.mark.parametrize("bound", list(C.E1_BOUNDS))
@pytest.mark.parametrize("order", ["kosten", "nummer"])
def test_experiment_eins_jede_schranke_erster_und_letzter_zustand(bound, order):
    at = app()
    at.selectbox(key="e1_bound").set_value(bound).run()
    at.radio(key="e1_order").set_value(order).run()
    slider = at.slider(key="e1_step")
    for value in (1, int(slider.max)):
        at.slider(key="e1_step").set_value(value).run()
        ok(at)
        assert f"**Zustand {value} von" in texts(at)


def test_experiment_eins_jeder_zustand_bei_wurzelpreisen():
    at = app()
    for value in range(1, int(at.slider(key="e1_step").max) + 1):
        at.slider(key="e1_step").set_value(value).run()
        ok(at)


def test_experiment_eins_wechsel_der_schranke_beginnt_vorn():
    at = app()
    at.slider(key="e1_step").set_value(5).run()
    at.selectbox(key="e1_bound").set_value("lp_stopp").run()
    assert ok(at).slider(key="e1_step").value == 1


@pytest.mark.parametrize("view", ["anteil", "lp_faul_stopp"])
def test_experiment_zwei_verteilung(view):
    at = app()
    at.selectbox(key="e2_view").set_value(view).run()
    ok(at)


@pytest.mark.parametrize("strategy", list(C.E3_STRATEGIES))
@pytest.mark.parametrize("stop", [False, True])
def test_experiment_drei_jede_strategie(strategy, stop):
    at = app()
    at.selectbox(key="e3_strategy").set_value(strategy).run()
    at.toggle(key="e3_stop").set_value(stop).run()
    ok(at)
    if strategy == "faul":
        assert "derselbe Baum" in texts(at)


def test_experiment_drei_mit_vorgerechneten_punkten_bei_15_kunden():
    at = app()
    at.slider(key="n").set_value(15).run()
    ok(at)
    assert "nur die eigenen Punkte" not in texts(at)
    at.toggle(key="e3_stop").set_value(True).run()
    ok(at)


@pytest.mark.parametrize("bound", list(C.E4_BOUNDS))
@pytest.mark.parametrize("order", list(C.ORDER_LABELS))
def test_experiment_vier_schranke_und_reihenfolge(bound, order):
    at = app()
    at.radio(key="e4_bound").set_value(bound).run()
    at.selectbox(key="e4_order").set_value(order).run()
    ok(at)


@pytest.mark.parametrize("start", list(C.E4_STARTS))
def test_experiment_vier_jeder_start(start):
    at = app()
    at.radio(key="e4_start").set_value(start).run()
    ok(at)
    if start == "keine":
        assert metric(at, "Optimum gefunden nach Knoten") != "von Anfang an bekannt"


@pytest.mark.parametrize("family, gaps", [("intervalle", None), ("luecke", 32), ("zweier", None), ("zufall", None)])
def test_experimente_fuenf_und_sechs_in_anderen_familien(family, gaps):
    at = app()
    at.selectbox(key="familie").set_value(family).run()
    if gaps:
        at.select_slider(key="gaps").set_value(gaps).run()
    ok(at)
    if family == "intervalle":
        assert "(Satz)" in texts(at)


@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
@pytest.mark.parametrize("family", ["touren", "zweier"])
def test_eckfaelle_der_kundenzahl(n, family):
    at = app()
    at.selectbox(key="familie").set_value(family).run()
    at.slider(key="n").set_value(n).run()
    ok(at)


@pytest.mark.parametrize("seed", [0, C.SEED_MAX])
def test_eckfaelle_des_seeds(seed):
    at = app()
    at.number_input(key="seed").set_value(seed).run()
    ok(at)


def test_pdf_erst_nach_klick():
    at = app()
    assert not [b for b in at.get("download_button")]
    at.button(key="pdf_button").click().run()
    ok(at)
    assert at.get("download_button")


def test_pdf_inhalt():
    import gwu_pdf_export

    data = gwu_pdf_export.build_pdf("Titel – mit Strich", "Instanz ≥ 3", "**Fett**", [("o1", "K1, K2", 7), ("o2", "K3", 5)])
    assert data.startswith(b"%PDF") and len(data) > 800


def test_permalink_wird_uebernommen_und_begrenzt():
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["familie"] = "zweier"
    at.query_params["n"] = "99"
    at.query_params["seed"] = "4"
    at.query_params["verfahren"] = "gibtsnicht"
    at.run()
    ok(at)
    assert at.selectbox(key="familie").value == "zweier" and at.slider(key="n").value == C.N_MAX
    assert at.number_input(key="seed").value == 4 and at.selectbox(key="verfahren").value == C.DEFAULT_METHOD


def test_kernexpander_und_formeln():
    at = app()
    labels = [e.label for e in at.expander]
    assert "So funktioniert Set Partitioning mit Schranken" in labels and "📐 Mathematische Formulierung" in labels
    assert "Dualpreise" in texts(at) and "reduzierten Kosten" in texts(at)
