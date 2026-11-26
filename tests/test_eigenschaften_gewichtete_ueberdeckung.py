"""Eigenschaften, die für das Verfahren gelten müssen, ohne dass man das richtige Ergebnis kennt."""

import math

import numpy as np
import pytest

import gwu_instanzen as I
import gwu_lp as L
import gwu_schranken as B
import gwu_suche as S
from conftest import kosten_problem, random_small
from gwu_core import apply_option, build_masks, open_items, root_state, bits
from gwu_rng import SplitMix64

INSTANCES = ([random_small(s, singles=True) for s in range(40)] + [I.touren(8, s) for s in range(1, 9)]
             + [I.zufallskosten(9, s, 20) for s in range(1, 7)] + [I.mit_luecken(10, s, 4) for s in range(1, 7)])


def states(kp, limit=300):
    """Alle Zustände des Baums mit der Standardregel (ohne Kürzen), höchstens `limit`."""
    masks = build_masks(kp.problem)
    stack, out = [root_state(masks)], []
    while stack and len(out) < limit:
        state = stack.pop()
        out.append(state)
        if not open_items(masks, state):
            continue
        item, length = S.naechstes_item(masks, state)
        for o in bits(masks.lists[item] & state.active):
            stack.append(apply_option(masks, state, o))
    return masks, out


def test_an_jedem_zustand_liegen_anteil_und_wurzelschranke_unter_der_lp():
    checked = 0
    for kp in INSTANCES[:30] + INSTANCES[40:48]:
        root = S.wurzel_lp(kp)
        y = [root.y[i] for i in range(kp.n)]
        A, c = L.lp_matrix(kp.problem.options, kp.n), np.array(kp.costs, dtype=float)
        listen = B.anteil_listen(kp.problem.options, kp.costs, kp.n)
        share = B.anteil_je_option(kp.problem.options, kp.costs)
        masks, found = states(kp, 60)
        for state in found:
            rest = bits(open_items(masks, state))
            if not rest or any(not masks.lists[i] & state.active for i in rest):
                continue
            lp = L.loese_lp(A, c, rest, bits(state.active))
            if lp.wert == math.inf:
                continue
            columns = bits(state.active)
            assert B.ist_dual_zulaessig(y, kp.problem.options, kp.costs, waehlbar=columns)
            assert B.lb_dual(y, rest) <= lp.wert + 1e-6
            assert B.lb_anteil(listen, share, state.active, rest) <= lp.wert + 1e-6
            prices = B.anteil_preise(listen, share, state.active, rest)
            dense = [prices.get(i, 0.0) for i in range(kp.n)]
            assert B.ist_dual_zulaessig(dense, kp.problem.options, kp.costs, waehlbar=columns)
            checked += 1
    assert checked > 300


@pytest.mark.parametrize("stop", [False, True])
def test_faul_hat_denselben_baum_wie_die_lp_an_jedem_zustand(stop):
    for number, kp in enumerate(INSTANCES):
        full = S.suche(kp, "lp", ganz_stopp=stop, max_bilder=20_000)
        lazy = S.suche(kp, "lp_faul", ganz_stopp=stop, max_bilder=20_000)
        assert [(p.eltern, p.option) for p in full.bilder] == [(p.eltern, p.option) for p in lazy.bilder], number
        assert lazy.knoten == full.knoten and lazy.lps <= full.lps + 0, number


def test_faul_mit_stopp_derselbe_baum_wenn_mehrere_lp_ecken_optimal_sind():
    """Regression (Fund des großen Orakel-Laufs): Bekam die LP an jedem Zustand die Spalten in Suchreihenfolge, die faule
    Fassung die Wurzel-LP aber in Nummernfolge, lieferte HiGHS hier verschiedene optimale Ecken, eine davon ganzzahlig, und
    die Bäume waren mit Ganzzahl-Stopp verschieden."""
    kp = I.mit_luecken(12, 5023, 8)
    full = S.suche(kp, "lp", ganz_stopp=True, max_bilder=20_000)
    lazy = S.suche(kp, "lp_faul", ganz_stopp=True, max_bilder=20_000)
    assert [(p.eltern, p.option) for p in full.bilder] == [(p.eltern, p.option) for p in lazy.bilder]


def test_die_lp_haengt_nicht_an_der_suchreihenfolge():
    kp = I.mit_luecken(12, 5023, 8)
    roots = {tuple(sorted(S.suche(kp, "lp", order).wurzel_y)) for order in ("nummer", "kosten", "reduziert")}
    assert len(roots) == 1


def test_eine_bessere_startschranke_gibt_nie_mehr_knoten():
    for kp in INSTANCES[:20] + INSTANCES[40:52]:
        optimum = S.suche(kp, "lp_faul", ganz_stopp=True).wert
        if optimum == math.inf:
            continue
        greedy = S.gieriger_start(kp)[0]
        for bound, stop in (("anteil", False), ("wurzel", False), ("lp", False), ("lp", True)):
            none = S.suche(kp, bound, ganz_stopp=stop).knoten
            with_greedy = S.suche(kp, bound, ganz_stopp=stop, start=greedy).knoten
            with_optimum = S.suche(kp, bound, ganz_stopp=stop, start=optimum).knoten
            assert with_optimum <= with_greedy <= none, (bound, stop)


def test_maximum_aus_beiden_ist_nie_schlechter():
    for kp in INSTANCES:
        both = S.suche(kp, "beide").knoten
        assert both <= S.suche(kp, "anteil").knoten and both <= S.suche(kp, "wurzel").knoten
        assert S.suche(kp, "lp").knoten <= both


@pytest.mark.parametrize("factor", [2, 7])
def test_kosten_mal_faktor_laesst_die_loesung_gleich(factor):
    for kp in INSTANCES[:30]:
        scaled = kosten_problem(kp.n, kp.problem.options, [factor * c for c in kp.costs])
        a, b = S.suche(kp, "lp_faul"), S.suche(scaled, "lp_faul")
        assert b.wert == (a.wert if a.wert == math.inf else factor * a.wert)
        if a.loesung is not None:
            assert scaled.cost(a.loesung) == b.wert


def test_umnummerieren_der_items_aendert_weder_optimum_noch_lp_wert():
    for seed, kp in enumerate(INSTANCES):
        rng = SplitMix64(seed)
        perm = list(range(kp.n))
        rng.shuffle(perm)
        renamed = kosten_problem(kp.n, [[perm[i] for i in o] for o in kp.problem.options], kp.costs)
        assert S.suche(renamed, "lp_faul").wert == S.suche(kp, "lp_faul").wert
        a, b = S.wurzel_lp(kp).wert, S.wurzel_lp(renamed).wert
        assert a == b == math.inf or a == pytest.approx(b, abs=1e-7)


def test_eine_zusaetzliche_option_verschlechtert_nichts():
    for seed, kp in enumerate(INSTANCES[:40]):
        rng = SplitMix64(seed + 5)
        extra = tuple(sorted({rng.below(kp.n), rng.below(kp.n)}))
        more = kosten_problem(kp.n, list(kp.problem.options) + [extra], list(kp.costs) + [1 + rng.below(30)])
        assert S.suche(more, "lp_faul").wert <= S.suche(kp, "lp_faul").wert


def test_gleicher_seed_gleiche_instanz_auch_in_zwei_prozessen():
    import os
    import subprocess
    import sys
    from pathlib import Path

    code = ("import gwu_instanzen as I, gwu_suche as S\n"
            "kp = I.touren(10, 7)\nr = S.suche(kp, 'lp_faul')\n"
            "print(kp.costs[:20], I.mit_luecken(10, 7, 3).problem.options[-3:], I.zufallskosten(8, 7, 10).costs, r.knoten, r.lps)")
    outputs = set()
    for hash_seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed}
        outputs.add(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True, env=env,
                                   cwd=Path(__file__).resolve().parent.parent).stdout)
    assert len(outputs) == 1
