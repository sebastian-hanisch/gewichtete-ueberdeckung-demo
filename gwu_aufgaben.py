"""Instanzen der App und die Läufe darauf: Aufbau je Familie, Verfahren, Stufen der Leiter, Wurzel-LP und Startschranken."""

from __future__ import annotations

import math

import gwu_constants as C
import gwu_instanzen as I
import gwu_lp as L
import gwu_ryanfoster as RF
import gwu_suche as S
from gwu_instanzen import Kostenproblem


def make_instance(family: str, n: int = C.DEFAULT_N, seed: int = C.DEFAULT_SEED, gaps: int = C.DEFAULT_GAPS) -> Kostenproblem:
    if family == "ring":
        return I.fuenferring()
    if family == "touren":
        return I.touren(n, seed)
    if family == "zweier":
        return I.touren(n, seed, kmax=2)
    if family == "intervalle":
        return I.intervalle(C.N_FIXED, seed)
    if family == "luecke":
        return I.mit_luecken(C.N_FIXED, seed, gaps)
    if family == "zufall":
        return I.zufallskosten(C.N_FIXED, seed, C.RANDOM_OPTIONS)
    raise ValueError(f"unbekannte Familie {family!r}")


def run_method(kp: Kostenproblem, method: str, order: str = "kosten", node_limit: int = C.LIVE_NODE_LIMIT,
               rf_limit: int = C.LIVE_RF_LIMIT, max_pictures: int = 0):
    """Ein Verfahren der App (siehe C.METHODS). Ryan-Foster hat keine Optionsreihenfolge."""
    if method == "rf":
        return RF.ryan_foster(kp, knotenlimit=rf_limit, max_bilder=max_pictures)
    _, bound, stop, depth = C.METHODS[method]
    return S.suche(kp, bound, order, ganz_stopp=stop, lp_tiefe=depth, knotenlimit=node_limit, max_bilder=max_pictures)


def root_summary(kp: Kostenproblem) -> dict:
    """Die Wurzel-LP: Wert, Ecke, Dualpreise, ganzzahlig, gebrochene Optionen."""
    r = S.wurzel_lp(kp)
    if r.wert == math.inf:
        return {"value": math.inf, "x": {}, "y": None, "integral": False, "fractional": []}
    fractional = sorted(o for o, v in r.x.items() if not (v < L.TOL_GANZ or v > 1 - L.TOL_GANZ))
    return {"value": r.wert, "x": r.x, "y": tuple(r.y[i] for i in range(kp.n)), "integral": L.ist_ganzzahlig(r.x),
            "fractional": fractional}


def start_value(kp: Kostenproblem, start: str, optimum: float) -> float:
    """Obere Schranke zu Beginn: keine, gierige Lösung oder das Optimum."""
    if start == "keine":
        return math.inf
    if start == "gierig":
        return S.gieriger_start(kp)[0]
    if start == "optimum":
        return optimum
    raise ValueError(f"unbekannter Start {start!r}")


def ladder_stages(n_items: int, family: str) -> list[str]:
    """Die live gerechneten Stufen der Schrankenleiter. Teilkosten nur bei kleinen Touren (sonst zu langsam)."""
    stages = []
    if family == "ring" or (family in C.TOUR_FAMILIES and n_items <= C.PARTIAL_COST_MAX_N):
        stages.append("teilkosten")
    return stages + ["anteil", "wurzel", "beide", "faul", "lp"]


def run_stage(kp: Kostenproblem, stage: str):
    if stage == "teilkosten":
        return S.suche(kp, "teilkosten", "kosten", knotenlimit=C.LIVE_NODE_LIMIT * 4)
    return run_method(kp, stage)


def depth_strategy(strategy: str) -> tuple[str, int | None]:
    """Experiment 3: 'faul' oder 'd1' bis 'd5' (LP nur an Zuständen mit weniger als d gesetzten Optionen) -> (Schranke, Tiefe)."""
    if strategy == "faul":
        return "lp_faul", None
    return "lp", int(strategy[1:])


def depth_counts(pictures, depth_of) -> dict[int, int]:
    """Zahl der Zustände je Tiefe (für große Suchbäume)."""
    counts: dict[int, int] = {}
    for p in pictures:
        counts[depth_of(p)] = counts.get(depth_of(p), 0) + 1
    return counts
