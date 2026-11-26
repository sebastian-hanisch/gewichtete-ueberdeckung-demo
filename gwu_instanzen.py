"""Instanzen der gewichteten exakten Überdeckung (Set Partitioning): Optionen mit ganzzahligen Kosten, alle Items primär.

Familien (alle ausgedacht, keine echten Daten):
* **Touren:** n Kunden zufällig im Quadrat 100 × 100, Depot in der Mitte; Option = Tour mit höchstens `kmax` Kunden, Kosten =
  kürzeste Rundreise Depot - Kunden - Depot, ganzzahlig gerundet. Nummerierung: erst alle Einzeltouren, dann die Zweier,
  dann die Dreier, je Größe lexikografisch.
* **Intervalle:** jede Option ist ein zusammenhängender Abschnitt der Item-Folge (Länge höchstens `kmax`), Kosten gleichverteilt
  ganzzahlig in [20, 20 + 20 · Länge]. Umnummeriert: dieselben Optionen mit zufällig vertauschten Item-Nummern.
  Mit Lücken: dazu zufällige Paare nicht benachbarter Items, Kosten in [20, 60].
* **Zufallskosten:** n Einzeloptionen zu Kosten 100 und m zufällige Optionen mit 2 bis 4 Items, Kosten 40 · Größe + [0, 40].
* **Fünferring:** das Handbeispiel (fünf Einzeloptionen, fünf Paare im Ring).

Zufall nur über SplitMix64 (`gwu_rng.py`); Entfernungen nur mit `math.sqrt` (nach IEEE 754 exakt gerundet)."""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

from gwu_core import Problem
from gwu_rng import SplitMix64

DEPOT = (50.0, 50.0)


@dataclass(frozen=True)
class Kostenproblem:
    """Problem mit Kosten je Option. `points` nur bei Touren: Lage der Kunden (Item-Nummer = Kundennummer)."""

    problem: Problem
    costs: tuple[int, ...]
    family: str
    points: tuple[tuple[float, float], ...] | None = None

    def __post_init__(self):
        if len(self.costs) != self.problem.n_options:
            raise ValueError("je Option genau eine Kostenzahl")
        if any(not isinstance(c, int) or c < 0 for c in self.costs):
            raise ValueError("Kosten sind nichtnegative ganze Zahlen")
        if self.problem.n_primary != self.problem.n_items:
            raise ValueError("in dieser Demo sind alle Items primär")

    @property
    def n(self) -> int:
        return self.problem.n_items

    @property
    def m(self) -> int:
        return self.problem.n_options

    def cost(self, selection) -> int:
        return sum(self.costs[o] for o in selection)


def _problem(n: int, options, prefix: str = "") -> Problem:
    return Problem(tuple(f"{prefix}{i + 1}" for i in range(n)), n, tuple(tuple(sorted(o)) for o in options))


def abstand(a, b) -> float:
    return math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]))


def punkte(n: int, seed: int) -> tuple[tuple[float, float], ...]:
    """n Kunden im Quadrat 100 × 100 mit zwei Nachkommastellen."""
    rng = SplitMix64(seed)
    return tuple((rng.below(10001) / 100, rng.below(10001) / 100) for _ in range(n))


def kuerzeste_rundreise(points, kunden) -> tuple[float, tuple[int, ...]]:
    """Kürzeste Rundreise Depot - alle Kunden - Depot durch Durchprobieren aller Reihenfolgen: (Länge, Reihenfolge)."""
    best = None
    for order in itertools.permutations(kunden):
        length = abstand(DEPOT, points[order[0]])
        for a, b in zip(order, order[1:]):
            length += abstand(points[a], points[b])
        length += abstand(points[order[-1]], DEPOT)
        if best is None or length < best[0]:
            best = (length, order)
    return best


def touren(n: int, seed: int, kmax: int = 3) -> Kostenproblem:
    pts = punkte(n, seed)
    options, costs = [], []
    for k in range(1, kmax + 1):
        for subset in itertools.combinations(range(n), k):
            options.append(subset)
            costs.append(round(kuerzeste_rundreise(pts, subset)[0]))
    return Kostenproblem(_problem(n, options, "K"), tuple(costs), "touren" if kmax == 3 else f"touren{kmax}", pts)


def intervalle(n: int, seed: int, kmax: int = 4) -> Kostenproblem:
    rng = SplitMix64(seed + 9000)
    options, costs = [], []
    for a in range(n):
        for k in range(1, kmax + 1):
            if a + k <= n:
                options.append(tuple(range(a, a + k)))
                costs.append(20 + rng.below(20 * k + 1))
    return Kostenproblem(_problem(n, options), tuple(costs), "intervalle")


def umnummeriert(kp: Kostenproblem, seed: int) -> Kostenproblem:
    """Dieselben Optionen und Kosten, die Items zufällig neu nummeriert (die Optionen behalten ihre Nummern)."""
    rng = SplitMix64(seed + 31000)
    perm = list(range(kp.n))
    rng.shuffle(perm)
    options = [tuple(perm[i] for i in o) for o in kp.problem.options]
    return Kostenproblem(_problem(kp.n, options), kp.costs, kp.family + "_um")


def mit_luecken(n: int, seed: int, extra: int) -> Kostenproblem:
    """Intervalle plus `extra` Optionen aus zwei nicht benachbarten Items (Kosten wie bei Länge 2: [20, 60])."""
    base = intervalle(n, seed)
    rng = SplitMix64(seed + 47000)
    options, costs = list(base.problem.options), list(base.costs)
    present = set(options)
    free_pairs = n * (n - 1) // 2 - (n - 1)  # nicht benachbarte Paare
    if extra > free_pairs:
        raise ValueError(f"höchstens {free_pairs} Lückenpaare bei n = {n}")
    while len(options) < base.m + extra:
        a, b = rng.below(n), rng.below(n)
        option = (min(a, b), max(a, b))
        if abs(a - b) >= 2 and option not in present:
            present.add(option)
            options.append(option)
            costs.append(20 + rng.below(41))
    return Kostenproblem(_problem(n, options), tuple(costs), "luecke")


def zufallskosten(n: int, seed: int, m: int) -> Kostenproblem:
    """Zufällige Optionen mit 2 bis 4 Items, dazu die Einzeloptionen (Kosten 100); Nummern in sortierter Folge."""
    rng = SplitMix64(seed + 5000)
    options = {(i,): 100 for i in range(n)}
    while len(options) < n + m:
        k = 2 + rng.below(3)
        s = set()
        while len(s) < k:
            s.add(rng.below(n))
        options[tuple(sorted(s))] = 40 * k + rng.below(41)
    keys = sorted(options)
    return Kostenproblem(_problem(n, keys), tuple(options[key] for key in keys), "zufall")


# Handbeispiel: Nummer o1..o5 Einzeloptionen, o6..o10 Paare im Fünferring (im Code ab 0).
FUENFERRING_OPTIONEN = ((0,), (1,), (2,), (3,), (4,), (0, 1), (1, 2), (2, 3), (3, 4), (0, 4))
FUENFERRING_KOSTEN = (6, 6, 6, 7, 6, 7, 8, 9, 8, 8)


def fuenferring() -> Kostenproblem:
    return Kostenproblem(_problem(5, FUENFERRING_OPTIONEN), FUENFERRING_KOSTEN, "ring")
