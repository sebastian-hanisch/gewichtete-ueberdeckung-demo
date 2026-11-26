"""Ryan-Foster-Verzweigung auf einer festen Menge von Optionen, mit LP an jedem Verzweigungsknoten.

Ist die Basislösung der LP gebrochen, gibt es ein Itempaar (r, s), dessen gemeinsam deckende Optionen zusammen einen Wert echt
zwischen 0 und 1 haben (Barnhart u. a.). Verzweigt wird in **zusammen** (nur Optionen, die r und s beide oder keines
enthalten) und **getrennt** (keine Option mit beiden). Gewählt wird das Paar mit dem Wert am nächsten an 1/2, bei Gleichstand
das kleinste Paar. Ist die LP-Lösung ganzzahlig, ist der Knoten erledigt. Gezählt werden **Verzweigungsknoten** (samt
Wurzel) und LPs; die Verzweigungsknoten sind eine andere Einheit als die Knoten von Algorithmus X."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

import gwu_lp as L
from gwu_core import Stop, is_exact_cover
from gwu_instanzen import Kostenproblem
from gwu_schranken import kuerzen

LEER = "ohne_spalte"       # ein Item hat keine Spalte mehr: erledigt, ohne LP
GESCHNITTEN = "geschnitten"
UNZULAESSIG = "lp_unzulaessig"
GANZZAHLIG = "ganzzahlig"
VERZWEIGT = "verzweigt"
TOL_PAAR = 1e-7


@dataclass(frozen=True)
class RFBild:
    nummer: int
    eltern: int | None
    kante: str | None                 # "zusammen" oder "getrennt" (vom Elternknoten hierher)
    paar_eltern: tuple[int, int] | None
    tiefe: int
    spalten: int
    wert: float | None                # LP-Wert
    status: str
    paar: tuple[int, int] | None = None


@dataclass(frozen=True)
class RFErgebnis:
    wert: float
    loesung: tuple[int, ...] | None
    knoten: int                       # Verzweigungsknoten samt Wurzel
    lps: int
    abbruch: bool
    wurzel_lp: float | None
    bilder: tuple[RFBild, ...] = ()


def paarwerte(options, x: dict[int, float]) -> dict[tuple[int, int], float]:
    """Je Itempaar die Summe der x-Werte der Optionen, die beide enthalten (nur Paare mit positiver Summe)."""
    sums: dict[tuple[int, int], float] = {}
    for o in sorted(x):
        items = sorted(options[o])
        for a in range(len(items)):
            for b in range(a + 1, len(items)):
                pair = (items[a], items[b])
                sums[pair] = sums.get(pair, 0.0) + x[o]
    return sums


def rf_paar(sums: dict[tuple[int, int], float], tol: float = TOL_PAAR) -> tuple[int, int] | None:
    """Das Paar mit gebrochenem Wert am nächsten an 1/2 (Gleichstand: kleinstes Paar); None, wenn keines gebrochen ist."""
    candidates = [(round(abs(v - 0.5), 9), pair) for pair, v in sums.items() if tol < v < 1.0 - tol]
    return min(candidates)[1] if candidates else None


def rf_kinder(options, spalten, r: int, s: int) -> tuple[list[int], list[int]]:
    """(zusammen, getrennt): die erlaubten Optionen der beiden Kinder."""
    zusammen = [o for o in spalten if (r in options[o]) == (s in options[o])]
    getrennt = [o for o in spalten if not (r in options[o] and s in options[o])]
    return zusammen, getrennt


def ryan_foster(kp: Kostenproblem, start: float = math.inf, knotenlimit: int | None = 100_000,
                max_bilder: int = 0, methode: str = L.METHODE) -> RFErgebnis:
    """Tiefensuche (erst „zusammen“, dann „getrennt“)."""
    options = kp.problem.options
    A = L.lp_matrix(options, kp.n)
    c = np.array(kp.costs, dtype=float)
    items = list(range(kp.n))
    stats = dict(knoten=0, lps=0)
    best = [start]
    found: list = [None]
    root: list = [None]
    bilder: list[RFBild] = []

    def visit(spalten, depth, parent, edge, parent_pair):
        if knotenlimit is not None and stats["knoten"] >= knotenlimit:
            raise Stop
        stats["knoten"] += 1
        number = stats["knoten"]

        def picture(value, status, pair=None):
            if number <= max_bilder:
                bilder.append(RFBild(number, parent, edge, parent_pair, depth, len(spalten), value, status, pair))

        covered = set()
        for o in spalten:
            covered.update(options[o])
        if len(covered) < kp.n:
            picture(None, LEER)
            return
        result = L.loese_lp(A, c, items, spalten, methode)
        stats["lps"] += 1
        if number == 1:
            root[0] = result.wert
        if result.wert == math.inf:
            picture(math.inf, UNZULAESSIG)
            return
        if kuerzen(0, result.wert, best[0]):
            picture(result.wert, GESCHNITTEN)
            return
        if L.ist_ganzzahlig(result.x):
            selection = L.gewaehlt(result.x)
            total = kp.cost(selection)
            if total < best[0]:
                best[0] = total
                found[0] = selection
            picture(result.wert, GANZZAHLIG)
            return
        pair = rf_paar(paarwerte(options, result.x))
        if pair is None:
            raise RuntimeError("gebrochene LP-Lösung ohne gebrochenes Itempaar (keine Basislösung?)")
        picture(result.wert, VERZWEIGT, pair)
        together, apart = rf_kinder(options, spalten, *pair)
        visit(together, depth + 1, number, "zusammen", pair)
        visit(apart, depth + 1, number, "getrennt", pair)

    aborted = False
    try:
        visit(list(range(kp.m)), 0, None, None, None)
    except Stop:
        aborted = True
    if found[0] is not None and not (is_exact_cover(kp.problem, found[0]) and kp.cost(found[0]) == best[0]):
        raise RuntimeError("Prüfung fehlgeschlagen: die gemeldete Lösung ist keine exakte Überdeckung mit diesen Kosten")
    return RFErgebnis(best[0], found[0], stats["knoten"], stats["lps"], aborted, root[0], tuple(bilder))
