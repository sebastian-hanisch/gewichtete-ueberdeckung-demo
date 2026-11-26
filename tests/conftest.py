"""Gemeinsame Fixtures und unabhängige Referenzen der Tests.

Die Mini-Instanz ist der Fünferring: Items 1 bis 5, Optionen o1 bis o5 einzeln (Kosten 6, 6, 6, 7, 6), o6 bis o10 die Paare
{1,2}, {2,3}, {3,4}, {4,5}, {1,5} (Kosten 7, 8, 9, 8, 8). Im Code ab 0 nummeriert: o1 = Option 0, Item 1 = Item 0.
Handwerte: LP 20 (jedes Paar zur Hälfte, Dualpreise 4, 3, 5, 4, 4), Anteilsschranke 19, Optimum 21 mit o6, o9, o3."""

import math
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gwu_core import Problem  # noqa: E402
from gwu_instanzen import Kostenproblem, fuenferring  # noqa: E402
from gwu_rng import SplitMix64  # noqa: E402


@pytest.fixture
def ring() -> Kostenproblem:
    return fuenferring()


def kosten_problem(n_items, options, costs, family="test") -> Kostenproblem:
    names = tuple(str(i + 1) for i in range(n_items))
    return Kostenproblem(Problem(names, n_items, tuple(tuple(sorted(o)) for o in options)), tuple(costs), family)


def triangle(cost=4) -> Kostenproblem:
    """Drei Items, drei Paare: LP mit x = 1/2 zulässig, eine exakte Überdeckung gibt es nicht."""
    return kosten_problem(3, [(0, 1), (1, 2), (0, 2)], [cost] * 3)


def random_small(seed: int, max_items: int = 6, max_options: int = 12, singles: bool = False) -> Kostenproblem:
    """Kleine Zufallsaufgabe ohne Garantie auf Zulässigkeit."""
    rng = SplitMix64(seed + 777)
    n = 3 + rng.below(max_items - 2)
    options = {}
    if singles:
        for i in range(n):
            options[(i,)] = 5 + rng.below(15)
    for _ in range(3 + rng.below(max_options - 2)):
        size = 1 + rng.below(min(3, n))
        chosen = set()
        while len(chosen) < size:
            chosen.add(rng.below(n))
        options.setdefault(tuple(sorted(chosen)), 1 + rng.below(20))
    keys = sorted(options)
    return kosten_problem(n, keys, [options[k] for k in keys])


# ------------------------------------------------------------------------------------------- unabhängige Referenzen

def brute_force(kp: Kostenproblem):
    """Alle Teilmengen der Optionen, ohne Bitmasken: (Optimum, Menge aller optimalen Auswahlen)."""
    best, found = math.inf, set()
    for k in range(kp.m + 1):
        for selection in combinations(range(kp.m), k):
            items = [i for o in selection for i in kp.problem.options[o]]
            if len(items) != kp.n or len(set(items)) != kp.n:
                continue
            cost = sum(kp.costs[o] for o in selection)
            if cost < best:
                best, found = cost, {selection}
            elif cost == best:
                found.add(selection)
    return best, found


def subset_dp(kp: Kostenproblem):
    """Teilmengen-DP über die bedeckten Items: jeweils das kleinste freie Item decken."""
    bits = [sum(1 << i for i in o) for o in kp.problem.options]
    by_smallest = [[o for o in range(kp.m) if min(kp.problem.options[o]) == i] for i in range(kp.n)]
    value = [math.inf] * (1 << kp.n)
    value[0] = 0
    for mask in range(1 << kp.n):
        if value[mask] == math.inf or mask == (1 << kp.n) - 1:
            continue
        free = 0
        while mask >> free & 1:
            free += 1
        for o in by_smallest[free]:
            if not bits[o] & mask:
                value[mask | bits[o]] = min(value[mask | bits[o]], value[mask] + kp.costs[o])
    return value[(1 << kp.n) - 1]


def _gauss(A, b):
    rows, n = len(b), len(A[0])
    M = [[Fraction(v) for v in line] + [Fraction(r)] for line, r in zip(A, b)]
    for s in range(n):
        p = next((z for z in range(s, rows) if M[z][s] != 0), None)
        if p is None:
            return None
        M[s], M[p] = M[p], M[s]
        for z in range(rows):
            if z != s and M[z][s] != 0:
                factor = M[z][s] / M[s][s]
                M[z] = [a - factor * c for a, c in zip(M[z], M[s])]
    if any(M[z][n] != 0 for z in range(n, rows)):
        return None
    return [M[z][n] / M[z][z] for z in range(n)]


def exact_lp(kp: Kostenproblem, items=None, columns=None):
    """LP-Wert exakt mit Brüchen: Minimum über alle Ecken (Träger linear unabhängiger Spalten). None: unzulässig."""
    items = list(range(kp.n)) if items is None else list(items)
    columns = list(range(kp.m)) if columns is None else list(columns)
    if not items:
        return Fraction(0)
    best = None
    for size in range(1, len(items) + 1):
        for support in combinations(columns, size):
            A = [[1 if i in kp.problem.options[o] else 0 for o in support] for i in items]
            x = _gauss(A, [1] * len(items))
            if x is None or min(x) < 0:
                continue
            value = sum(Fraction(kp.costs[o]) * v for o, v in zip(support, x))
            if best is None or value < best:
                best = value
    return best
