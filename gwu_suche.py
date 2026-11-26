"""Branch-and-Bound über Algorithmus X: billigste exakte Überdeckung auf einer gegebenen Menge von Optionen.

Aufbau aus den Einheiten von gwu_core.py (Item wählen, Optionen setzen, Zurücknehmen = alten Zustand weiterverwenden) und den
Schranken aus gwu_schranken.py und gwu_lp.py. Regeln:
* **Item:** die Standardregel (kleinste Liste, Gleichstand kleinste Nummer). Eine leere Liste ist eine Sackgasse und wird vor
  jeder Schranke erkannt, ohne LP.
* **Optionen** eines Items in der gewählten Reihenfolge: Nummern, Kosten je Item (Voreinstellung) oder reduzierte Kosten der
  Wurzel-Dualpreise (Gleichstand jeweils kleinste Nummer). Dazu werden die Optionen intern neu nummeriert; jede LP bekommt
  die Spalten trotzdem in Originalnummern, damit die gefundene LP-Ecke nicht von der Suchreihenfolge abhängt.
* **Kürzen:** wenn ⌈bisherige Kosten + untere Schranke⌉ >= beste bekannte Lösung.
* **Zähler:** Knoten = gesetzte Optionen ohne Wurzel; LPs = Aufrufe von HiGHS. Die Wurzel-LP wird je Lauf höchstens einmal
  gelöst: ihre Dualpreise dienen als Wurzelpreise und ihre Lösung als LP am Wurzelzustand.

Schranken: "keine" (gar nicht kürzen), "teilkosten" (y = 0), "anteil", "wurzel", "beide" (Maximum aus Anteil und Wurzel),
"lp" (an jedem Zustand eine LP; mit `lp_tiefe` nur an Zuständen mit weniger gesetzten Optionen, darunter Anteil), "lp_faul"
(erst das Maximum aus Anteil und Wurzel, die LP nur, wenn das nicht kürzt)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

import gwu_lp as L
from gwu_core import Problem, State, Stop, apply_option, bits, build_masks, choose_item, is_exact_cover, is_solved, root_state
from gwu_instanzen import Kostenproblem
from gwu_schranken import anteil_je_option, kuerzen, lb_dual, reduzierte_kosten

SCHRANKEN = ("keine", "teilkosten", "anteil", "wurzel", "beide", "lp", "lp_faul")
ORDNUNGEN = ("nummer", "kosten", "reduziert")
WURZEL_PREISE_NOETIG = ("wurzel", "beide", "lp_faul")

# Zustände in der Aufzeichnung
SACKGASSE = "sackgasse"
GESCHNITTEN = "geschnitten"
GANZZAHLIG = "ganzzahlig"
LOESUNG_NEU = "loesung_neu"
LOESUNG_ALT = "loesung_nicht_besser"
VERZWEIGT = "verzweigt"
UNZULAESSIG = "lp_unzulaessig"


@dataclass(frozen=True)
class Knotenbild:
    """Ein besuchter Zustand (für die Anzeige des Suchbaums); Nummern in Besuchsfolge, Wurzel = 1."""

    nummer: int
    eltern: int | None
    option: int | None          # Option (Originalnummer), die vom Elternzustand hierher führt
    tiefe: int
    kosten: int                 # Kosten der gesetzten Optionen
    item: int | None
    schranke: float | None      # kosten + untere Schranke, falls eine berechnet wurde
    status: str
    beste: float                # beste bekannte Lösung beim Eintritt


@dataclass(frozen=True)
class Ergebnis:
    wert: float                       # beste bekannte Lösung (unendlich: keine)
    loesung: tuple[int, ...] | None   # ihre Optionen (Originalnummern); None, wenn nur die Startschranke bekannt ist
    knoten: int
    lps: int
    abbruch: bool                     # Knotenlimit erreicht: nichts bewiesen
    wurzel_lp: float | None           # Wert der Wurzel-LP, falls gelöst
    wurzel_y: tuple[float, ...] | None
    knoten_bei_bestwert: int | None   # Knotenzahl, als die beste Lösung gefunden wurde
    sackgassen: int
    geschnitten: int
    ganzzahlig: int                   # Zustände, die durch eine ganzzahlige LP-Lösung erledigt wurden
    bilder: tuple[Knotenbild, ...] = ()

    @property
    def bewiesen(self) -> bool:
        return not self.abbruch

    @property
    def zulaessig(self) -> bool:
        return self.wert < math.inf


def naechstes_item(masks, state) -> tuple[int, int]:
    """Standardregel aus dem Kern: (Item, Länge seiner Liste)."""
    return choose_item(masks, state, "smallest")


def ordne_optionen(options, costs, ordnung: str, y=None) -> tuple[int, ...]:
    """Die Optionsnummern in Suchreihenfolge. 'reduziert' braucht Dualpreise y (Werte auf 7 Stellen gerundet, damit
    Rundungsrauschen die Gleichstandsregel nicht kippt)."""
    if ordnung == "nummer":
        return tuple(range(len(options)))
    if ordnung == "kosten":
        share = anteil_je_option(options, costs)
        return tuple(sorted(range(len(options)), key=lambda o: (share[o], o)))
    if ordnung == "reduziert":
        if y is None:
            raise ValueError("die Reihenfolge nach reduzierten Kosten braucht Dualpreise")
        rc = reduzierte_kosten(y, options, costs)
        return tuple(sorted(range(len(options)), key=lambda o: (round(rc[o], 7), o)))
    raise ValueError(f"unbekannte Reihenfolge {ordnung!r}")


def umsortiert(problem: Problem, order) -> Problem:
    """Dieselben Optionen, intern in der Folge `order` nummeriert (neue Nummer k = alte Nummer order[k])."""
    return Problem(problem.items, problem.n_primary, tuple(problem.options[o] for o in order))


def gieriger_start(kp: Kostenproblem) -> tuple[float, tuple[int, ...] | None]:
    """Startlösung: wiederholt die verträgliche Option mit den kleinsten Kosten je Item setzen (Gleichstand: kleinste Nummer).
    (unendlich, None) bei Sackgasse."""
    masks = build_masks(kp.problem)
    order = ordne_optionen(kp.problem.options, kp.costs, "kosten")
    state = root_state(masks)
    chosen: list[int] = []
    while not is_solved(masks, state):
        for o in order:
            if (state.active >> o) & 1:
                chosen.append(o)
                state = apply_option(masks, state, o)
                break
        else:
            return math.inf, None
    return kp.cost(chosen), tuple(sorted(chosen))


def wurzel_lp(kp: Kostenproblem, methode: str = L.METHODE) -> L.LPErgebnis:
    A = L.lp_matrix(kp.problem.options, kp.n)
    return L.loese_lp(A, np.array(kp.costs, dtype=float), range(kp.n), range(kp.m), methode)


def _anteil_masken(options, costs, n_items, order):
    """Zweite Bitmasken in der Folge (Anteil, Nummer): das niedrigste gesetzte Bit je Item ist seine Option mit kleinstem Anteil.
    Rückgabe: (Listen, Anteile in dieser Folge, je Suchoption ihre Konfliktmaske in dieser Folge)."""
    share = anteil_je_option(options, costs)
    by_share = sorted(range(len(options)), key=lambda o: (share[o], o))
    position = [0] * len(options)
    for k, o in enumerate(by_share):
        position[o] = k
    lists = [0] * n_items
    for o, items in enumerate(options):
        for i in items:
            lists[i] |= 1 << position[o]
    conflicts = []
    for o in order:
        conflict = 0
        for i in options[o]:
            conflict |= lists[i]
        conflicts.append(conflict)
    return lists, [share[o] for o in by_share], conflicts


def suche(kp: Kostenproblem, schranke: str = "lp_faul", ordnung: str = "kosten", start: float = math.inf,
          ganz_stopp: bool = False, lp_tiefe: int | None = None, knotenlimit: int | None = 3_000_000,
          max_bilder: int = 0, wurzel: L.LPErgebnis | None = None, methode: str = L.METHODE) -> Ergebnis:
    """Branch-and-Bound (nur Zusammensetzen der Einheiten).

    `start`: Wert einer bekannten Lösung (obere Schranke zu Beginn; die Suche meldet dann nur echt billigere Lösungen).
    `wurzel`: schon gelöste Wurzel-LP (sonst wird sie bei Bedarf hier gelöst); sie zählt in jedem Fall als eine LP."""
    if schranke not in SCHRANKEN:
        raise ValueError(f"unbekannte Schranke {schranke!r}")
    stats = dict(knoten=0, lps=0, sackgassen=0, geschnitten=0, ganzzahlig=0)
    n = kp.n
    c = np.array(kp.costs, dtype=float)
    A = None
    root_lp = None
    needs_root = schranke in WURZEL_PREISE_NOETIG or ordnung == "reduziert"
    if schranke in ("lp", "lp_faul") or needs_root:
        A = L.lp_matrix(kp.problem.options, n)
    if needs_root:
        root_lp = wurzel if wurzel is not None else L.loese_lp(A, c, range(n), range(kp.m), methode)
        stats["lps"] += 1
        if root_lp.wert == math.inf:  # ohne zulässige LP gibt es keine zulässige Lösung
            return Ergebnis(start, None, 0, stats["lps"], False, math.inf, None, None, 0, 0, 0)
    y_root = None if root_lp is None else tuple(root_lp.y[i] for i in range(n))

    order = ordne_optionen(kp.problem.options, kp.costs, ordnung, y_root)
    inner = umsortiert(kp.problem, order)
    masks = build_masks(inner)
    inner_costs = [kp.costs[o] for o in order]
    share_lists, share_sorted, share_conflicts = _anteil_masken(kp.problem.options, kp.costs, n, order)

    best = [start]
    found: list = [None]
    when = [None]
    chosen: list[int] = []
    bilder: list[Knotenbild] = []

    def picture(number, parent, via, cost, item, bound, status, best_before):
        if number <= max_bilder:
            bilder.append(Knotenbild(number, parent, None if via is None else order[via], len(chosen), cost, item, bound,
                                     status, best_before))

    def visit(state: State, share_active: int, cost: int, parent: int | None, via: int | None) -> None:
        nonlocal root_lp
        number = stats["knoten"] + 1
        best_before = best[0]
        if is_solved(masks, state):
            better = cost < best[0]
            if better:
                best[0] = cost
                found[0] = tuple(sorted(order[k] for k in chosen))
                when[0] = stats["knoten"]
            picture(number, parent, via, cost, None, cost, LOESUNG_NEU if better else LOESUNG_ALT, best_before)
            return
        item, length = naechstes_item(masks, state)
        if length == 0:
            stats["sackgassen"] += 1
            picture(number, parent, via, cost, item, None, SACKGASSE, best_before)
            return
        kind = schranke
        if kind == "lp" and lp_tiefe is not None and len(chosen) >= lp_tiefe:
            kind = "anteil"
        bound = None
        offene = bits(masks.primary & ~state.covered)
        if kind in ("anteil", "beide", "lp_faul"):
            lb = 0.0
            for i in offene:
                hit = share_lists[i] & share_active
                lb += share_sorted[(hit & -hit).bit_length() - 1]
            if kind in ("beide", "lp_faul"):
                lb = max(lb, lb_dual(y_root, offene))
        elif kind == "wurzel":
            lb = lb_dual(y_root, offene)
        elif kind == "teilkosten":
            lb = 0.0
        else:
            lb = None
        if lb is not None:
            bound = cost + lb
            if kuerzen(cost, lb, best[0]):
                stats["geschnitten"] += 1
                picture(number, parent, via, cost, item, bound, GESCHNITTEN, best_before)
                return
        if kind in ("lp", "lp_faul"):
            if not chosen and root_lp is not None:
                result = root_lp                                   # schon gelöst: nicht zweimal rechnen
            else:
                # Spalten immer in Originalnummern: Die gefundene LP-Ecke hängt so nicht von der Suchreihenfolge ab.
                columns = sorted(order[k] for k in bits(state.active))
                result = L.loese_lp(A, c, offene, columns, methode)
                stats["lps"] += 1
                if not chosen:
                    root_lp = result
            if result.wert == math.inf:
                stats["geschnitten"] += 1
                picture(number, parent, via, cost, item, math.inf, UNZULAESSIG, best_before)
                return
            bound = cost + result.wert
            if kuerzen(cost, result.wert, best[0]):
                stats["geschnitten"] += 1
                picture(number, parent, via, cost, item, bound, GESCHNITTEN, best_before)
                return
            if ganz_stopp and L.ist_ganzzahlig(result.x):
                stats["ganzzahlig"] += 1
                rest = L.gewaehlt(result.x)
                total = cost + kp.cost(rest)
                if total < best[0]:
                    best[0] = total
                    found[0] = tuple(sorted([order[k] for k in chosen] + list(rest)))
                    when[0] = stats["knoten"]
                picture(number, parent, via, cost, item, bound, GANZZAHLIG, best_before)
                return
        picture(number, parent, via, cost, item, bound, VERZWEIGT, best_before)
        options = bits(masks.lists[item] & state.active)
        for k in options:
            if knotenlimit is not None and stats["knoten"] >= knotenlimit:
                raise Stop
            stats["knoten"] += 1
            chosen.append(k)
            visit(apply_option(masks, state, k), share_active & ~share_conflicts[k], cost + inner_costs[k], number, k)
            chosen.pop()

    aborted = False
    try:
        visit(root_state(masks), (1 << kp.m) - 1, 0, None, None)
    except Stop:
        aborted = True
    if found[0] is not None and not (is_exact_cover(kp.problem, found[0]) and kp.cost(found[0]) == best[0]):
        raise RuntimeError("Prüfung fehlgeschlagen: die gemeldete Lösung ist keine exakte Überdeckung mit diesen Kosten")
    y_out = y_root
    wurzel_wert = None
    if root_lp is not None:
        wurzel_wert = root_lp.wert
        if y_out is None and root_lp.y is not None:
            y_out = tuple(root_lp.y[i] for i in range(n))
    return Ergebnis(best[0], found[0], stats["knoten"], stats["lps"], aborted, wurzel_wert, y_out, when[0],
                    stats["sackgassen"], stats["geschnitten"], stats["ganzzahlig"], tuple(bilder))


def knoten_ohne_kuerzen(n: int, kmax: int = 3) -> int:
    """Knoten des Baums ganz ohne Kürzen auf den Touren (alle Teilmengen bis `kmax` Kunden als Optionen), ohne Suche:
    Die Standardregel deckt stets ein offenes Item; f(k) = Σ_{g=1..kmax} C(k-1, g-1) · (1 + f(k-g)), f(0) = 0."""
    f = [0] * (n + 1)
    for k in range(1, n + 1):
        f[k] = sum(math.comb(k - 1, g - 1) * (1 + f[k - g]) for g in range(1, min(kmax, k) + 1))
    return f[n]
