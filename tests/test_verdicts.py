"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): je Zweig und je Schwelle eine Aussage, jede Zahl im Text."""

import math

import gwu_evaluation as E


def test_formate():
    assert E.fmt_int(24228.4) == "24 228" and E.fmt_int(math.inf) == "–"
    assert E.fmt_dec(1171.25, 1) == "1 171,2" and E.fmt_med(24228.5) == "24 228,5" and E.fmt_med(10.0) == "10"
    assert E.fmt_val(20.0000000001) == "20" and E.fmt_val(553.5) == "553,5" and E.fmt_val(0.25) == "0,25"
    assert E.fmt_pct(0.0955) == "9,6 %" or E.fmt_pct(0.0955) == "9,5 %"
    assert E.lps_word(1) == "1 LP" and E.lps_word(2) == "2 LPs" and E.nodes_word(1) == "1 Knoten"


def test_luecke_ohne_zulaessige_loesung():
    assert E.gap(21, 20) == 1 / 21
    assert E.gap(math.inf, 6) == 0.0 and E.gap(0, 0) == 0.0


def test_kennzahlen_aus_tabellenform():
    assert E.count_fewer([1, 2, 3], [2, 2, 2]) == 1
    assert E.factor_range([10, 0, 6], [5, 0, 2]) == (0.0, 2.0, 3.0)
    block = {"rf": {"lps": [1, 3, 5]}, "item_faul_stopp": {"lps": [2, 3, 4]}, "item_lp_stopp": {"lps": [9, 3, 9]}}
    assert E.rf_counts(block) == (1, 1, 2, 3)
    tables = {"ladder": {"9": {"lp": {"lps": [10, 20]}, "lp_faul": {"lps": [1, 5]}}}}
    assert E.lazy_savings(tables) == (0.75, 0.9)
    assert E.ladder_median({"ladder": {"9": {"a": {"nodes": [1, 2, 3, 4]}}}}, 9, "a") == 2.5
    assert E.aborted_count({"aborted": [0, 1, 1]}) == 2


# ------------------------------------------------------------------------------------------------------------ Hauptansicht

def test_hauptverdikt_ganzzahlig_gebrochen_abbruch_unzulaessig():
    kind, text = E.verdict_main("LP faul", 553, 553.0, True, 553, 0, 1, False)
    assert kind == "success" and "**553**" in text and "schon ganzzahlig" in text and "LP faul: 0 Knoten, 1 LP" in text
    kind, text = E.verdict_main("LP faul", 21, 20.0, False, 21, 8, 4, False)
    assert kind == "info" and "Lücke 4,76 %" in text and "gebrochen" in text and "8 Knoten, 4 LPs" in text
    kind, text = E.verdict_main("Anteilsschranke", 21, 20.0, False, 25, 250000, 0, True)
    assert kind == "warning" and "Abgebrochen" in text and "bisher gefundene Auswahl 25" in text
    kind, text = E.verdict_main("Anteilsschranke", 21, 20.0, False, math.inf, 5, 0, True)
    assert "noch keine Lösung" in text
    kind, text = E.verdict_main("LP faul", math.inf, 6.0, False, math.inf, 3, 1, False)
    assert kind == "error" and "Keine zulässige Lösung" in text
    assert "7 Verzweigungsknoten" in E.verdict_main("RF", 21, 20.0, False, 21, 7, 7, False, "Verzweigungsknoten")[1]


# ------------------------------------------------------------------------------------------------------------ Experiment 1

def test_handverdikt_drei_vergleiche_und_reduzierte_kosten():
    kind, text = E.verdict_hand(20, 21, {"anteil": 8, "wurzel": 11}, "anteil", "Kosten je Item")
    assert kind == "info" and "**weniger** Knoten (8)" in text and "(11)" in text and "reduzierten" not in text
    assert "**mehr** Knoten (30)" in E.verdict_hand(20, 21, {"anteil": 30, "wurzel": 11}, "lp", "x")[1]
    assert "gleich viele Knoten (11)" in E.verdict_hand(20, 21, {"anteil": 11, "wurzel": 11}, "lp", "x")[1]
    text = E.verdict_hand(20, 21, {"anteil": 8, "wurzel": 11}, "wurzel", "Kosten je Item")[1]
    assert "größer als 0 ist" in text and "Sobald 21 bekannt ist" in text
    # gebrochener LP-Wert 19,5, Optimum 21: gekürzt ab Summe > ⌈21 - 1 - 19,5⌉ = 1
    assert "größer als 1 ist" in E.verdict_hand(19.5, 21, {"anteil": 8, "wurzel": 11}, "wurzel", "x")[1]


# ------------------------------------------------------------------------------------------------------------ Experiment 2

def ladder(anteil, wurzel, full=(5, 4, False)):
    return {"anteil": (anteil, 0, False), "wurzel": (wurzel, 1, False), "lp": full}


def test_leiterverdikt_nennt_ausnahme_nur_wenn_sie_vorliegt():
    kind, text = E.verdict_ladder(ladder(100, 40))
    assert kind == "info" and "Anteil 100 Knoten, Wurzelpreise 40 Knoten und 1 LP" in text and "Ausnahme" not in text
    assert "LP an jedem Zustand 5 Knoten und 4 LPs" in text
    assert "Ausnahme" in E.verdict_ladder(ladder(8, 11))[1]
    assert "gleich viele" in E.verdict_ladder(ladder(11, 11))[1]


def test_leiterverdikt_mit_abbruch():
    rows = {"anteil": (250000, 0, True), "wurzel": (300000, 1, False), "lp": (5, 4, False)}
    kind, text = E.verdict_ladder(rows)
    assert kind == "warning" and "mindestens 250 000 Knoten" in text and "Ausnahme" not in text


# ------------------------------------------------------------------------------------------------------------ Experiment 3

def test_faul_verdikt_zweige():
    kind, text = E.verdict_lazy("faul", False, (575, 566), (575, 51), True, False)
    assert kind == "success" and "derselbe Baum" in text and "(575 Knoten)" in text and "51 statt 566 LPs" in text
    kind, text = E.verdict_lazy("faul", True, (0, 1), (0, 1), True, False)
    assert kind == "info" and "keine LP" in text and "beide mit Ganzzahl-Stopp" in text
    assert E.verdict_lazy("faul", False, (575, 566), (575, 51), False, False)[0] == "error"
    assert E.verdict_lazy("faul", False, (575, 566), (574, 51), True, False)[0] == "error"
    assert E.verdict_lazy("faul", False, (575, 566), (575, 51), True, True)[0] == "warning"


def test_tiefen_verdikt():
    kind, text = E.verdict_lazy("d3", False, (575, 566), (1730, 254), True, False)
    assert kind == "info" and "Tiefe unter 3: 1 730 Knoten und 254 LPs" in text and "575 Knoten und 566 LPs" in text
    assert "ändert die Tiefengrenze nichts" in E.verdict_lazy("d5", False, (4, 5), (4, 5), True, False)[1]


# ------------------------------------------------------------------------------------------------------------ Experiment 4

def test_start_verdikt_zweige():
    kind, text = E.verdict_start(100, 110, 1000, 900, 50, "Anteil", False)
    assert kind == "info" and "(110) liegt 10,0 % über dem Optimum (100)" in text
    assert "spart 100 von 1 000 Knoten (10,0 %)" in text and "blieben 50 Knoten" in text
    kind, text = E.verdict_start(100, 110, 1000, 1000, 50, "Anteil", False)
    assert kind == "warning" and "spart keinen Knoten" in text
    kind, text = E.verdict_start(100, 100, 40, 40, 40, "LP", False)
    assert kind == "info" and "schon das Optimum" in text
    assert "Sackgasse" in E.verdict_start(100, math.inf, 40, 40, 20, "LP", False)[1]
    assert E.verdict_start(100, 110, 1000, 900, 50, "Anteil", True)[0] == "warning"


# ------------------------------------------------------------------------------------------------------------ Experiment 5

def test_ganzzahl_verdikt_zweige():
    kind, text = E.verdict_integral(True, 553, 553, 0, 96, 100, False)
    assert kind == "success" and "ganzzahlig" in text and "96 von 100" in text and "Satz" not in text
    kind, text = E.verdict_integral(False, 20, 21, 5, None, None, False)
    assert kind == "warning" and "5 Optionen" in text and "Lücke 4,76 %" in text and "Instanzen" not in text
    assert "(Satz)" in E.verdict_integral(True, 300, 300, 0, 100, 100, True)[1]
    assert E.verdict_integral(True, math.inf, math.inf, 0, None, None, False)[0] == "error"


# ------------------------------------------------------------------------------------------------------------ Experiment 6

def test_rf_verdikt_zweige():
    kind, text = E.verdict_rf(2, 30, 5, False, ("Touren, 12 Kunden", 5, 0, 5, 10))
    assert kind == "success" and "Ryan-Foster löst 2 LPs, weniger als die faule Item-Verzweigung (5)" in text
    assert "weniger LPs in 5, mehr in 0, gleich viele in 5 von 10" in text
    kind, text = E.verdict_rf(1, 4, 1, False, None)
    assert kind == "info" and "gleich viele wie die faule" in text and "Vorgerechnet" not in text
    kind, text = E.verdict_rf(9, 4, 12, False, None)
    assert kind == "info" and "mehr als die Item-Verzweigung mit LP an jedem Zustand (4)" in text
    assert E.verdict_rf(1, 1, 1, True, None)[0] == "warning"
