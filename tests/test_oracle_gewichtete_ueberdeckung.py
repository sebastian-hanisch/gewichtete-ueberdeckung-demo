"""Orakel: jede Variante der Suche und Ryan-Foster gegen andere Rechenwege - Aufzählung aller Teilmengen (auch unzulässige
Aufgaben), Teilmengen-DP, HiGHS-MILP, LP exakt mit Brüchen, Formel für den Baum ohne Kürzen. Der große Lauf mit mehr
Instanzen wurde beim Bau außerhalb des Repos gerechnet."""

import itertools
import math

import numpy as np
import pytest
from scipy.optimize import Bounds, LinearConstraint, milp

import gwu_instanzen as I
import gwu_lp as L
import gwu_ryanfoster as RF
import gwu_suche as S
from conftest import brute_force, exact_lp, random_small, subset_dp

VARIANTS = [(bound, stop) for bound in S.SCHRANKEN for stop in ((False, True) if bound.startswith("lp") else (False,))]


def milp_value(kp, covering=False):
    A = L.lp_matrix(kp.problem.options, kp.n)
    upper = np.inf if covering else 1
    result = milp(np.array(kp.costs, dtype=float), constraints=LinearConstraint(A, 1, upper), integrality=np.ones(kp.m),
                  bounds=Bounds(0, 1), options={"mip_rel_gap": 0})
    if result.status == 2:
        return math.inf
    assert result.status == 0, result.message
    return round(result.fun)


def test_das_orakel_selbst_am_handbeispiel(ring):
    assert brute_force(ring) == (21, {(2, 5, 8)})
    assert subset_dp(ring) == milp_value(ring) == 21
    assert exact_lp(ring) == 20


@pytest.mark.parametrize("block", range(4))
def test_alle_varianten_gegen_alle_teilmengen(block):
    infeasible = 0
    for seed in range(block * 25, (block + 1) * 25):
        kp = random_small(seed)
        optimum, solutions = brute_force(kp)
        infeasible += optimum == math.inf
        assert subset_dp(kp) == optimum
        for bound, stop in VARIANTS:
            for order in S.ORDNUNGEN:
                result = S.suche(kp, bound, order, ganz_stopp=stop)
                if order == "reduziert" and result.wurzel_lp == math.inf:
                    assert optimum == math.inf                # ohne zulässige Wurzel-LP keine Dualpreise
                assert result.wert == optimum, (seed, bound, stop, order)
                if optimum < math.inf:
                    assert result.loesung in solutions
                else:
                    assert result.loesung is None
        rf = RF.ryan_foster(kp)
        assert rf.wert == optimum, seed
        greedy, _ = S.gieriger_start(kp)
        assert greedy >= optimum
    assert infeasible < 25


def test_es_gibt_unzulaessige_aufgaben_im_orakel():
    assert sum(brute_force(random_small(s))[0] == math.inf for s in range(100)) >= 10


@pytest.mark.parametrize("family, build", [
    ("touren", lambda s: I.touren(8, s)),
    ("zweier", lambda s: I.touren(9, s, kmax=2)),
    ("intervalle", lambda s: I.intervalle(12, s)),
    ("zufall", lambda s: I.zufallskosten(10, s, 30)),
])
def test_varianten_gegen_dp_und_milp(family, build):
    for seed in range(1, 7):
        kp = build(seed)
        optimum = subset_dp(kp)
        assert milp_value(kp) == optimum
        greedy, _ = S.gieriger_start(kp)
        for bound, stop in VARIANTS:
            if bound == "keine":
                continue
            for start in (math.inf, greedy, optimum):
                result = S.suche(kp, bound, "kosten", ganz_stopp=stop, start=start)
                assert result.wert == optimum, (family, seed, bound, stop, start)
        assert RF.ryan_foster(kp).wert == optimum
        for depth in (0, 1, 2, 4):
            assert S.suche(kp, "lp", lp_tiefe=depth).wert == optimum


def test_baum_ohne_kuerzen_gegen_die_formel():
    for n in range(2, 10):
        kp = I.touren(n, 3)
        assert S.suche(kp, "keine").knoten == S.knoten_ohne_kuerzen(n)
    for n in range(2, 9):
        kp = I.touren(n, 5, kmax=2)
        assert S.suche(kp, "keine").knoten == S.knoten_ohne_kuerzen(n, kmax=2)


def test_formel_gegen_direkte_aufzaehlung_der_bloecke():
    """Knoten ohne Kürzen = Zahl aller Folgen von Blöcken, die jeweils das kleinste offene Item decken."""
    def count(rest):
        if not rest:
            return 0
        others = rest[1:]                                     # das kleinste offene Item steckt in jedem Block
        total = 0
        for size in range(0, 3):
            for extra in itertools.combinations(others, size):
                remaining = [i for i in others if i not in extra]
                total += 1 + count(remaining)
        return total

    for n in range(1, 8):
        assert count(list(range(n))) == S.knoten_ohne_kuerzen(n)


def test_lp_gegen_brueche_an_wurzel_und_teilproblemen():
    checked = 0
    for seed in range(60):
        kp = random_small(seed, max_items=5, max_options=10)
        A = L.lp_matrix(kp.problem.options, kp.n)
        c = np.array(kp.costs, dtype=float)
        for items, columns in (((tuple(range(kp.n))), tuple(range(kp.m))),
                               (tuple(range(1, kp.n)), tuple(o for o in range(kp.m) if 0 not in kp.problem.options[o]))):
            ours = L.loese_lp(A, c, items, columns)
            exact = exact_lp(kp, items, columns)
            if exact is None:
                assert ours.wert == math.inf
            else:
                assert ours.wert == pytest.approx(float(exact), abs=1e-7)
                assert sum(ours.y.values()) == pytest.approx(ours.wert, abs=1e-7)        # starke Dualität
            checked += 1
    assert checked == 120


def test_intervalle_haben_immer_eine_ganzzahlige_ecke_auch_umnummeriert():
    for seed in range(1, 41):
        for kp in (I.intervalle(12, seed), I.umnummeriert(I.intervalle(12, seed), seed)):
            root = S.wurzel_lp(kp)
            assert L.ist_ganzzahlig(root.x)
            assert root.wert == pytest.approx(subset_dp(kp))


def test_ueberdeckung_gibt_auf_den_touren_dasselbe_optimum():
    """Teiltouren sind zulässig und nie teurer (Dreiecksungleichung, Rundung ist monoton): Partitionierung = Überdeckung."""
    for seed in range(1, 13):
        kp = I.touren(10, seed)
        assert milp_value(kp, covering=True) == milp_value(kp)


def test_kuerzeste_rundreise_gegen_alle_reihenfolgen():
    pts = I.punkte(6, 9)
    for subset in itertools.combinations(range(6), 3):
        lengths = []
        for order in itertools.permutations(subset):
            path = [I.DEPOT] + [pts[i] for i in order] + [I.DEPOT]
            lengths.append(sum(math.dist(a, b) for a, b in zip(path, path[1:])))
        assert I.kuerzeste_rundreise(pts, subset)[0] == pytest.approx(min(lengths), rel=1e-12)
