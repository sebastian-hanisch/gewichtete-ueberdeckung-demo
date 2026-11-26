"""Jede Einheit an der Mini-Instanz (Fünferring) von Hand (DEMO-PLAYBOOK §1b)."""

import math

import numpy as np
import pytest

import gwu_lp as L
import gwu_ryanfoster as RF
import gwu_schranken as B
import gwu_suche as S
from gwu_core import apply_option, build_masks, root_state, solve
from conftest import triangle

Y = (4, 3, 5, 4, 4)                                   # Dualpreise der LP an der Wurzel
PAARE = (5, 6, 7, 8, 9)                               # o6 bis o10


def shares(ring):
    return B.anteil_je_option(ring.problem.options, ring.costs)


def lists(ring):
    return B.anteil_listen(ring.problem.options, ring.costs, ring.n)


def test_ring_hat_elf_exakte_ueberdeckungen_und_optimum_21(ring):
    found = solve(ring.problem, store_limit=None).found
    assert len(found) == 11
    assert sorted(ring.cost(s) for s in found)[:2] == [21, 22]
    assert min(found, key=ring.cost) == (2, 5, 8)                 # o3, o6, o9


def test_anteil_je_option_und_listen(ring):
    assert shares(ring)[5] == 3.5 and shares(ring)[0] == 6
    assert lists(ring)[0] == (5, 9, 0)                            # Item 1: o6 (3,5), o10 (4), o1 (6)


def test_anteil_preise_und_schranke_an_der_wurzel(ring):
    prices = B.anteil_preise(lists(ring), shares(ring), (1 << ring.m) - 1, range(ring.n))
    assert prices == {0: 3.5, 1: 3.5, 2: 4.0, 3: 4.0, 4: 4.0}
    assert B.lb_anteil(lists(ring), shares(ring), (1 << ring.m) - 1, range(ring.n)) == 19.0


def test_anteil_preise_nur_ueber_waehlbare_optionen(ring):
    masks = build_masks(ring.problem)
    state = apply_option(masks, root_state(masks), 5)             # o6 = {1,2}
    prices = B.anteil_preise(lists(ring), shares(ring), state.active, [2, 3, 4])
    assert prices == {2: 4.5, 3: 4.0, 4: 4.0}                     # Item 3: o8 (4,5), Items 4 und 5: o9 (4)


def test_anteil_preise_ohne_wahlbare_option_sind_unendlich(ring):
    assert B.anteil_preise(lists(ring), shares(ring), 0, [0]) == {0: math.inf}


def test_lb_dual_und_teilkosten(ring):
    assert B.lb_dual(Y, range(5)) == 20
    assert B.lb_dual(Y, [2, 3]) == 9
    assert B.lb_dual((-2.0, 5.0), [0]) == -2.0                    # Dualpreise duerfen negativ sein


def test_dualzulaessigkeit(ring):
    options, costs = ring.problem.options, ring.costs
    assert B.ist_dual_zulaessig(Y, options, costs)
    assert not B.ist_dual_zulaessig((5, 3, 5, 4, 4), options, costs)       # o6: 5 + 3 > 7
    assert B.ist_dual_zulaessig((5, 3, 5, 4, 4), options, costs, waehlbar=[0, 1])


def test_reduzierte_kosten_von_hand(ring):
    assert list(B.reduzierte_kosten(Y, ring.problem.options, ring.costs)) == [2, 3, 1, 3, 2, 0, 0, 0, 0, 0]


def test_jede_loesung_kostet_lp_wert_plus_reduzierte_kosten(ring):
    rc = B.reduzierte_kosten(Y, ring.problem.options, ring.costs)
    for s in solve(ring.problem, store_limit=None).found:
        assert ring.cost(s) == 20 + sum(rc[o] for o in s)


def test_lp_an_der_wurzel(ring):
    result = S.wurzel_lp(ring)
    assert result.wert == pytest.approx(20)
    assert result.x == pytest.approx({o: 0.5 for o in PAARE})
    assert [result.y[i] for i in range(5)] == pytest.approx(list(Y))


def test_lp_unzulaessiges_teilproblem_und_leere_items(ring):
    A = L.lp_matrix(ring.problem.options, ring.n)
    c = np.array(ring.costs, dtype=float)
    assert L.loese_lp(A, c, [0, 1, 2], [0, 1]) == L.UNZULAESSIG    # Item 3 hat keine Spalte
    assert L.loese_lp(A, c, [0], []) == L.UNZULAESSIG
    assert L.loese_lp(A, c, [], [0]).wert == 0.0


def test_ist_ganzzahlig_toleranzraender():
    assert L.ist_ganzzahlig({0: 1.0, 1: 5e-8})
    assert L.ist_ganzzahlig({0: 1 - 5e-8})
    assert not L.ist_ganzzahlig({0: 1 - 2e-7})
    assert not L.ist_ganzzahlig({0: 0.5})
    assert L.gewaehlt({3: 1.0, 7: 0.0}) == (3,)


def test_naechstes_item_gleichstand_kleinste_nummer(ring):
    masks = build_masks(ring.problem)
    assert S.naechstes_item(masks, root_state(masks)) == (0, 3)    # alle Items haben drei Optionen


def test_ordne_optionen_nummer_kosten_reduziert(ring):
    options, costs = ring.problem.options, ring.costs
    assert S.ordne_optionen(options, costs, "nummer") == tuple(range(10))
    by_cost = S.ordne_optionen(options, costs, "kosten")
    assert [o for o in by_cost if 0 in options[o]] == [5, 9, 0]    # Item 1: o6, o10, o1
    by_reduced = S.ordne_optionen(options, costs, "reduziert", Y)
    assert by_reduced[:5] == (5, 6, 7, 8, 9)                       # reduzierte Kosten 0, in Nummernfolge
    assert by_reduced[5] == 2                                      # o3 mit reduzierten Kosten 1
    with pytest.raises(ValueError):
        S.ordne_optionen(options, costs, "reduziert")
    with pytest.raises(ValueError):
        S.ordne_optionen(options, costs, "zufall")


def test_umsortiert_behaelt_die_optionen(ring):
    inner = S.umsortiert(ring.problem, (9, 0))
    assert inner.options == (ring.problem.options[9], ring.problem.options[0])


def test_kuerzen_grenze_inklusive_und_toleranz():
    assert B.kuerzen(20, 1, 21)                                    # ⌈21⌉ ≥ 21
    assert B.kuerzen(0, 20.5, 21)                                  # aufgerundet 21
    assert not B.kuerzen(0, 20.0000001, 21)                        # innerhalb der Toleranz: 20
    assert not B.kuerzen(0, 20.0, 21)
    assert B.kuerzen(0, 20.001, 21)
    assert not B.kuerzen(10, 5, math.inf)                          # ohne Lösung wird nichts gekürzt ...
    assert B.kuerzen(10, math.inf, math.inf)                       # ... außer die LP ist unzulässig
    assert B.kuerzen(0, -3.0, -3)                                  # negative Schranken sind erlaubt


def test_gieriger_start_am_fuenferring(ring):
    # Kosten je Item: o6 (3,5) zuerst, dann o9 {4,5} (4), dann bleibt o3 (Item 3)
    assert S.gieriger_start(ring) == (21, (2, 5, 8))


def test_gieriger_start_in_der_sackgasse():
    assert S.gieriger_start(triangle()) == (math.inf, None)


def test_paarwerte_und_rf_paar_am_ring(ring):
    x = {o: 0.5 for o in PAARE}
    sums = RF.paarwerte(ring.problem.options, x)
    assert sums == {(0, 1): 0.5, (1, 2): 0.5, (2, 3): 0.5, (3, 4): 0.5, (0, 4): 0.5}
    assert RF.rf_paar(sums) == (0, 1)                              # Gleichstand: kleinstes Paar


def test_rf_paar_naechst_an_einhalb_und_keins():
    assert RF.rf_paar({(0, 1): 0.25, (2, 3): 0.6, (4, 5): 1.0}) == (2, 3)
    assert RF.rf_paar({(0, 1): 1.0, (2, 3): 1e-9}) is None


def test_rf_kinder_wie_von_hand(ring):
    together, apart = RF.rf_kinder(ring.problem.options, range(ring.m), 0, 1)
    assert together == [2, 3, 4, 5, 7, 8]                          # o3, o4, o5, o6, o8, o9
    assert apart == [0, 1, 2, 3, 4, 6, 7, 8, 9]


def test_knoten_ohne_kuerzen_von_hand():
    assert S.knoten_ohne_kuerzen(1) == 1
    assert S.knoten_ohne_kuerzen(2) == 3                            # {1} dann {2}; {1,2}
    assert S.knoten_ohne_kuerzen(9) == 25935
    assert S.knoten_ohne_kuerzen(12) == 3_447_300


def test_suche_rechnet_die_anteilsschranke_wie_die_schleifenfassung(ring):
    from gwu_instanzen import touren

    for kp in (ring, touren(9, 1), touren(10, 4)):
        result = S.suche(kp, "anteil", max_bilder=10_000)
        masks = build_masks(kp.problem)
        listen = B.anteil_listen(kp.problem.options, kp.costs, kp.n)
        share = B.anteil_je_option(kp.problem.options, kp.costs)
        state_of = {1: root_state(masks)}
        for picture in result.bilder:
            if picture.eltern is not None:
                state_of[picture.nummer] = apply_option(masks, state_of[picture.eltern], picture.option)
            if picture.schranke is None or picture.status not in (S.VERZWEIGT, S.GESCHNITTEN):
                continue
            state = state_of[picture.nummer]
            open_items = [i for i in range(kp.n) if not state.covered >> i & 1]
            expected = picture.kosten + B.lb_anteil(listen, share, state.active, open_items)
            assert picture.schranke == pytest.approx(expected, rel=1e-12)


def test_unbekannte_schranke():
    from gwu_instanzen import fuenferring

    with pytest.raises(ValueError):
        S.suche(fuenferring(), "lagrange")
