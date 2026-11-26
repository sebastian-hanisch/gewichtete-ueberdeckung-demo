"""Instanzfamilien: Format, Struktur, Grenzen."""

import itertools

import pytest

import gwu_instanzen as I
import gwu_aufgaben as T
import gwu_constants as C
from conftest import kosten_problem


def contiguous(option):
    return max(option) - min(option) == len(option) - 1


def test_fuenferring_format(ring):
    assert ring.n == 5 and ring.m == 10 and ring.costs == (6, 6, 6, 7, 6, 7, 8, 9, 8, 8)
    assert ring.problem.options[9] == (0, 4)


@pytest.mark.parametrize("n, m", [(9, 129), (12, 298), (15, 575), (18, 987), (21, 1561)])
def test_zahl_der_tour_optionen(n, m):
    assert sum(len(list(itertools.combinations(range(n), k))) for k in (1, 2, 3)) == m
    if n <= 18:
        assert I.touren(n, 1).m == m


def test_touren_nummerierung_nach_groesse():
    kp = I.touren(6, 1)
    sizes = [len(o) for o in kp.problem.options]
    assert sizes == sorted(sizes)
    assert kp.problem.options[:6] == tuple((i,) for i in range(6))
    assert len(kp.points) == 6 and all(0 <= x <= 100 and 0 <= y <= 100 for x, y in kp.points)


def test_zweiertouren():
    kp = I.touren(15, 1, kmax=2)
    assert kp.m == 15 + 105 and max(map(len, kp.problem.options)) == 2 and kp.family == "touren2"


def test_einzeltour_ist_hin_und_zurueck():
    kp = I.touren(5, 2)
    assert kp.costs[0] == round(2 * I.abstand(I.DEPOT, kp.points[0]))


def test_intervalle_sind_zusammenhaengend():
    kp = I.intervalle(24, 3)
    assert kp.m == 90 and all(contiguous(o) for o in kp.problem.options)
    assert all(20 <= c <= 20 + 20 * len(o) for o, c in zip(kp.problem.options, kp.costs))


def test_umnummeriert_behaelt_kosten_und_groessen():
    a = I.intervalle(24, 3)
    b = I.umnummeriert(a, 3)
    assert b.costs == a.costs and [len(o) for o in b.problem.options] == [len(o) for o in a.problem.options]
    assert not all(contiguous(o) for o in b.problem.options)


def test_luecken_sind_neue_nicht_benachbarte_paare():
    base = I.intervalle(24, 5)
    for extra in (1, 8, 32):
        kp = I.mit_luecken(24, 5, extra)
        added = kp.problem.options[base.m:]
        assert kp.problem.options[:base.m] == base.problem.options and len(added) == extra == len(set(added))
        assert all(len(o) == 2 and o[1] - o[0] >= 2 and 20 <= c <= 60 for o, c in zip(added, kp.costs[base.m:]))


def test_zu_viele_luecken():
    with pytest.raises(ValueError):
        I.mit_luecken(4, 1, 4)          # nur 3 nicht benachbarte Paare


def test_zufallskosten():
    kp = I.zufallskosten(24, 1, 120)
    assert kp.m == 144
    singles = [c for o, c in zip(kp.problem.options, kp.costs) if len(o) == 1]
    assert singles == [100] * 24
    assert all(40 * len(o) <= c <= 40 * len(o) + 40 for o, c in zip(kp.problem.options, kp.costs) if len(o) > 1)


def test_kostenproblem_prueft_eingaben():
    with pytest.raises(ValueError):
        kosten_problem(2, [(0,), (1,)], [1])
    with pytest.raises(ValueError):
        kosten_problem(2, [(0, 1)], [-1])
    with pytest.raises(ValueError):
        kosten_problem(2, [(0, 1)], [1.5])


@pytest.mark.parametrize("family", list(C.FAMILY_LABELS))
def test_jede_familie_der_app_laesst_sich_bauen_und_ist_zulaessig(family):
    import gwu_suche as S

    kp = T.make_instance(family, 8, 1, 2)
    assert S.suche(kp, "lp_faul", ganz_stopp=True).zulaessig


def test_unbekannte_familie():
    with pytest.raises(ValueError):
        T.make_instance("quadrat")
