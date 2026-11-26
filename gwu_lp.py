"""LP-Relaxation min c·x, jedes Item genau einmal, x >= 0 (HiGHS über SciPy). Die Dualpreise y sind die Schattenpreise der
Item-Zeilen.

Der LP-Wert ist eindeutig. Die gefundene Ecke x und die Dualpreise y sind es im Allgemeinen nicht: welche der optimalen
Lösungen ein Löser liefert, kann je nach Version und Plattform verschieden sein."""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
from scipy.optimize import linprog

METHODE = "highs-ds"  # dualer Simplex: liefert eine Ecke (Basislösung)
TOL_GANZ = 1e-7


class LPErgebnis(NamedTuple):
    wert: float                     # unendlich: unzulässig
    x: dict[int, float] | None      # Option -> Wert, nur Werte über 1e-9
    y: dict[int, float] | None      # Item -> Dualpreis


UNZULAESSIG = LPErgebnis(math.inf, None, None)


def lp_matrix(options, n_items: int) -> np.ndarray:
    """0/1-Matrix: Zeilen = Items, Spalten = Optionen."""
    A = np.zeros((n_items, len(options)))
    for o, items in enumerate(options):
        for i in items:
            A[i, o] = 1.0
    return A


def loese_lp(A: np.ndarray, c: np.ndarray, items, spalten, methode: str = METHODE) -> LPErgebnis:
    """LP auf den Zeilen `items` mit den Spalten `spalten` (beides Listen von Nummern)."""
    items, spalten = list(items), list(spalten)
    if not items:
        return LPErgebnis(0.0, {}, {})
    if not spalten:
        return UNZULAESSIG
    result = linprog(c[spalten], A_eq=A[np.ix_(items, spalten)], b_eq=np.ones(len(items)), bounds=(0, None), method=methode)
    if result.status == 2:
        return UNZULAESSIG
    if result.status != 0:
        raise RuntimeError(f"HiGHS meldet Status {result.status}: {result.message}")
    x = {o: float(v) for o, v in zip(spalten, result.x) if v > 1e-9}
    y = {i: float(v) for i, v in zip(items, result.eqlin.marginals)}
    return LPErgebnis(float(result.fun), x, y)


def ist_ganzzahlig(x: dict[int, float], tol: float = TOL_GANZ) -> bool:
    """Sind alle Werte innerhalb von `tol` bei 0 oder 1?"""
    return all(abs(v) < tol or abs(1.0 - v) < tol for v in x.values())


def gewaehlt(x: dict[int, float]) -> tuple[int, ...]:
    """Die Optionen einer ganzzahligen LP-Lösung."""
    return tuple(sorted(o for o, v in x.items() if v > 0.5))
