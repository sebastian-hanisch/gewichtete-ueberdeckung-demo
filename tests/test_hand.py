"""Die Handtabelle des Fünferrings (Knoten / LPs) für jede Schranke und beide Reihenfolgen, die Suchbaumbilder und
Ryan-Foster von Hand. Die faule Fassung braucht eine LP weniger, als eine Fassung, die die Wurzel-LP zweimal löst."""

import pytest

import gwu_ryanfoster as RF
import gwu_suche as S

# (Schranke, Ganzzahl-Stopp): (Knoten, LPs) für Nummernfolge und Kosten je Item
TABLE = {
    ("keine", False): ((26, 0), (26, 0)),
    ("teilkosten", False): ((26, 0), (23, 0)),
    ("anteil", False): ((16, 0), (8, 0)),
    ("wurzel", False): ((22, 1), (11, 1)),
    ("lp", False): ((16, 13), (8, 7)),
    ("lp", True): ((3, 4), (3, 4)),
    ("lp_faul", False): ((16, 8), (8, 4)),
    ("lp_faul", True): ((3, 3), (3, 2)),
}


@pytest.mark.parametrize("key", list(TABLE), ids=[f"{a}{'+stopp' if b else ''}" for a, b in TABLE])
def test_handtabelle(ring, key):
    bound, stop = key
    for order, expected in zip(("nummer", "kosten"), TABLE[key]):
        result = S.suche(ring, bound, order, ganz_stopp=stop)
        assert (result.knoten, result.lps) == expected, order
        assert result.wert == 21 and result.loesung == (2, 5, 8) and not result.abbruch


def test_ohne_kuerzen_zaehlt_die_reihenfolge_nicht(ring):
    assert S.suche(ring, "keine", "nummer").knoten == S.suche(ring, "keine", "kosten").knoten == 26


def test_beide_am_ring_ist_nie_schlechter_als_die_einzelnen(ring):
    both = S.suche(ring, "beide")
    assert both.knoten <= min(S.suche(ring, "anteil").knoten, S.suche(ring, "wurzel").knoten)


def test_bilder_der_wurzel_und_zaehler(ring):
    result = S.suche(ring, "wurzel", max_bilder=100)
    root = result.bilder[0]
    assert root.nummer == 1 and root.eltern is None and root.tiefe == 0 and root.status == S.VERZWEIGT
    assert root.schranke == pytest.approx(20)
    assert len(result.bilder) == result.knoten + 1
    assert result.wurzel_lp == pytest.approx(20)
    assert result.wurzel_y == pytest.approx((4, 3, 5, 4, 4))
    solutions = [p for p in result.bilder if p.status == S.LOESUNG_NEU]
    assert solutions[-1].kosten == 21
    assert result.knoten_bei_bestwert == solutions[-1].nummer - 1


def test_ryan_foster_von_hand(ring):
    """Wurzel gebrochen; zusammen (1,2): LP ganzzahlig 21; getrennt: LP ganzzahlig 22, wird gekürzt."""
    result = RF.ryan_foster(ring, max_bilder=10)
    assert (result.knoten, result.lps, result.wert) == (3, 3, 21)
    assert result.wurzel_lp == pytest.approx(20)
    first, second, third = result.bilder
    assert first.status == RF.VERZWEIGT and first.paar == (0, 1)
    assert second.kante == "zusammen" and second.status == RF.GANZZAHLIG and second.wert == pytest.approx(21)
    assert third.kante == "getrennt" and third.status == RF.GESCHNITTEN and third.wert == pytest.approx(22)


def test_mit_bekanntem_optimum_ist_der_baum_ein_beweis(ring):
    result = S.suche(ring, "lp", start=21)
    assert result.wert == 21 and result.loesung is None and result.knoten_bei_bestwert is None
