"""Randfälle: ein Item, unzulässige Aufgaben, Kosten null, Gleichstände, Rechenlimits."""

import math

import pytest

import gwu_instanzen as I
import gwu_lp as L
import gwu_ryanfoster as RF
import gwu_suche as S
import gwu_aufgaben as T
from conftest import kosten_problem, triangle


@pytest.mark.parametrize("bound", S.SCHRANKEN)
def test_ein_item(bound):
    kp = kosten_problem(1, [(0,), (0,)], [5, 3])
    result = S.suche(kp, bound)
    assert result.wert == 3 and result.loesung == (1,)
    assert RF.ryan_foster(kp).wert == 3


def test_ein_item_in_der_tour_familie():
    kp = I.touren(1, 1)
    assert kp.m == 1 and S.suche(kp, "lp_faul").loesung == (0,)


def test_zwei_items():
    kp = kosten_problem(2, [(0,), (1,), (0, 1)], [2, 2, 4])
    result = S.suche(kp, "lp_faul", ganz_stopp=True)
    assert result.wert == 4 and kp.cost(result.loesung) == 4


@pytest.mark.parametrize("bound, stop", [("keine", False), ("anteil", False), ("wurzel", False), ("beide", False),
                                         ("lp", False), ("lp", True), ("lp_faul", True)])
def test_dreieck_ist_unzulaessig_obwohl_die_lp_zulaessig_ist(bound, stop):
    kp = triangle()
    assert S.wurzel_lp(kp).wert == pytest.approx(6)
    result = S.suche(kp, bound, ganz_stopp=stop)
    assert not result.zulaessig and result.loesung is None and not result.abbruch


def test_dreieck_ryan_foster():
    result = RF.ryan_foster(triangle())
    assert result.wert == math.inf and result.loesung is None


def test_dreieck_mit_einzeloptionen_lp_6_optimum_7():
    kp = kosten_problem(3, [(0, 1), (1, 2), (0, 2), (0,), (1,), (2,)], [4, 4, 4, 3, 3, 3])
    assert S.wurzel_lp(kp).wert == pytest.approx(6)
    assert S.suche(kp, "lp_faul").wert == 7


def test_ohne_zulaessige_lp_keine_wurzelpreise():
    kp = kosten_problem(2, [(0,)], [1])
    for bound in S.WURZEL_PREISE_NOETIG:
        result = S.suche(kp, bound)
        assert not result.zulaessig and result.knoten == 0 and result.lps == 1 and result.wurzel_lp == math.inf
    assert not S.suche(kp, "lp").zulaessig
    assert S.suche(kp, "anteil").sackgassen == 1


def test_kosten_null():
    kp = kosten_problem(3, [(0,), (1,), (2,), (0, 1, 2)], [0, 0, 0, 0])
    for bound in S.SCHRANKEN:
        assert S.suche(kp, bound).wert == 0


def test_gleichstand_erste_loesung_in_suchreihenfolge():
    kp = kosten_problem(2, [(0, 1), (0,), (1,)], [4, 2, 2])
    result = S.suche(kp, "teilkosten", "nummer")
    assert result.wert == 4 and result.loesung == (0,)                # die zweite Lösung ist nicht billiger


def test_knotenlimit_meldet_abbruch_ohne_beweis():
    kp = I.touren(12, 1)
    result = S.suche(kp, "teilkosten", knotenlimit=500)
    assert result.abbruch and result.knoten == 500 and not result.bewiesen
    full = S.suche(kp, "lp_faul", ganz_stopp=True)
    assert result.wert >= full.wert


def test_rf_knotenlimit():
    kp = I.touren(15, 9)                                          # gebrochene Wurzel: mehr als ein Knoten
    assert RF.ryan_foster(kp).knoten > 1
    result = RF.ryan_foster(kp, knotenlimit=1)
    assert result.abbruch and result.knoten == 1


def test_lp_tiefe_null_ist_die_anteilsschranke():
    kp = I.touren(10, 2)
    a, b = S.suche(kp, "lp", lp_tiefe=0), S.suche(kp, "anteil")
    assert (a.knoten, a.lps, a.wert) == (b.knoten, 0, b.wert)


def test_lp_tiefe_eins_loest_nur_die_wurzel():
    kp = I.touren(10, 2)
    result = S.suche(kp, "lp", lp_tiefe=1)
    assert result.lps == 1 and result.knoten == S.suche(kp, "anteil").knoten


def test_start_gleich_optimum_findet_nichts_besseres():
    kp = I.touren(9, 4)
    optimum = S.suche(kp, "lp_faul").wert
    result = S.suche(kp, "lp_faul", start=optimum)
    assert result.wert == optimum and result.loesung is None
    assert T.start_value(kp, "keine", optimum) == math.inf
    assert T.start_value(kp, "optimum", optimum) == optimum
    with pytest.raises(ValueError):
        T.start_value(kp, "zufall", optimum)


def test_ganzzahlige_wurzel_braucht_keine_knoten():
    kp = I.intervalle(12, 2)
    result = S.suche(kp, "lp_faul", ganz_stopp=True)
    assert result.knoten == 0 and result.lps == 1 and result.ganzzahlig == 1
    assert L.ist_ganzzahlig(S.wurzel_lp(kp).x)


def test_stufen_der_leiter():
    assert T.ladder_stages(11, "touren")[0] == "teilkosten"
    assert "teilkosten" not in T.ladder_stages(12, "touren")
    assert T.ladder_stages(5, "ring")[0] == "teilkosten"
    assert "teilkosten" not in T.ladder_stages(24, "intervalle")


def test_tiefenzaehlung_und_strategien():
    assert T.depth_counts([1, 1, 2], lambda p: p) == {1: 2, 2: 1}
    assert T.depth_strategy("faul") == ("lp_faul", None)
    assert T.depth_strategy("d3") == ("lp", 3)
