"""Untere Schranken als zulässige Dualpreise. Jede Regel ist eine eigene Funktion (nur Standardbibliothek).

**Dualpreise** y sind ein Preis je Item, so gewählt, dass keine wählbare Option billiger ist als die Summe der Preise ihrer
Items: Σ_{i in o} y_i <= c_o. Dann kostet jede Vervollständigung eines Zustands mindestens die Summe der Preise der noch
offenen Items (schwache Dualität). Die **reduzierten Kosten** einer Option sind c_o - Σ_{i in o} y_i >= 0.

Stufen: Teilkosten (y = 0), Anteil (y_i = kleinstes c_o / |o| über die wählbaren Optionen mit i), Wurzel-Dualpreise
(optimale y der LP an der Wurzel, fest), LP (optimale y der LP am Zustand, siehe gwu_lp.py)."""

from __future__ import annotations

import math

EPS = 1e-6


def anteil_je_option(options, costs) -> tuple[float, ...]:
    """Kosten je Item der Option: c_o / |o|."""
    return tuple(costs[o] / len(items) for o, items in enumerate(options))


def anteil_listen(options, costs, n_items) -> tuple[tuple[int, ...], ...]:
    """Je Item seine Optionen, aufsteigend nach (Anteil, Nummer)."""
    share = anteil_je_option(options, costs)
    return tuple(tuple(sorted((o for o, items in enumerate(options) if i in items), key=lambda o: (share[o], o)))
                 for i in range(n_items))


def anteil_preise(listen, share, active: int, offene) -> dict[int, float]:
    """Dualpreise der Anteilsschranke: je offenem Item der kleinste Anteil unter den wählbaren Optionen (Bitmaske `active`).
    Ein Item ohne wählbare Option bekommt unendlich (Sackgasse)."""
    prices = {}
    for i in offene:
        prices[i] = next((share[o] for o in listen[i] if (active >> o) & 1), math.inf)
    return prices


def lb_anteil(listen, share, active: int, offene) -> float:
    """Anteilsschranke in der einfachen Schleifenfassung (die Suche rechnet sie schneller auf Bitmasken, gleiche Werte)."""
    return sum(anteil_preise(listen, share, active, offene).values())


def lb_dual(y, offene) -> float:
    """Summe fester Dualpreise über die offenen Items. Preise dürfen negativ sein (Gleichungsnebenbedingungen)."""
    return sum(y[i] for i in offene)


def reduzierte_kosten(y, options, costs) -> tuple[float, ...]:
    return tuple(costs[o] - sum(y[i] for i in items) for o, items in enumerate(options))


def ist_dual_zulaessig(y, options, costs, waehlbar=None, tol: float = EPS) -> bool:
    """Gilt Σ_{i in o} y_i <= c_o für jede wählbare Option (None: alle)?"""
    chosen = range(len(options)) if waehlbar is None else waehlbar
    return all(sum(y[i] for i in options[o]) <= costs[o] + tol for o in chosen)


def kuerzen(kosten: float, lb: float, best: float, eps: float = EPS) -> bool:
    """Zweig abschneiden? Die Kosten sind ganzzahlig, deshalb darf auf die nächste ganze Zahl aufgerundet werden; gekürzt wird,
    wenn auch das nicht billiger als die beste bekannte Lösung werden kann (Grenze inklusive). lb = unendlich kürzt immer."""
    if lb == math.inf:
        return True
    if best == math.inf:
        return False
    return math.ceil(kosten + lb - eps) >= best
