"""Kern: Algorithmus X für die exakte Überdeckung auf Bitmasken (nur Standardbibliothek).

Herkunft: unveränderte Kopie des Codes von axu_core.py aus der algorithmus-x-demo
(https://github.com/sebastian-hanisch/algorithmus-x-demo); nur dieser Modulkopf ist neu. tests/test_kopie.py vergleicht den Code
mit der Quelle, wenn sie neben diesem Repo liegt. Erweiterungen für Kosten und Schranken stehen in eigenen Modulen
(gwu_suche.py, gwu_schranken.py): `solve` hat keinen Haken für Schranken, die Suche mit Schranken setzt deshalb ihre eigene
Rekursion aus den Einheiten hier zusammen.

Gegeben sind Items und Optionen (Knuth); OR-Texte führen Items als Zeilen und Optionen als Spalten einer 0/1-Matrix.
Zähleinheit **Knoten** = gesetzte Optionen, ohne die Wurzel. Standardregel: das offene primäre Item mit der kleinsten Liste, bei
Gleichstand die kleinste Item-Nummer; die Optionen in Nummernfolge; eine leere Liste beendet den Zweig."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, NamedTuple, Sequence

# Die vier Fälle eines Zustands, nach der Länge der gewählten Liste bzw. „kein primäres Item offen“.
DEAD = "dead"          # Sackgasse: die gewählte Liste ist leer
FORCED = "forced"      # erzwungen: die gewählte Liste hat genau eine Option
BRANCH = "branch"      # Verzweigung: mindestens zwei Optionen
SOLUTION = "solution"  # alle primären Items sind belegt
KINDS = (DEAD, FORCED, BRANCH, SOLUTION)


# --------------------------------------------------------------------------------------------------------------- Problem

@dataclass(frozen=True)
class Problem:
    """Eine exakte Überdeckung. `items` sind die Namen; die ersten `n_primary` sind primär. Jede Option ist ein Tupel
    verschiedener Item-Nummern mit mindestens einem primären Item (Voraussetzung: sonst könnte die Suche sie nie wählen)."""

    items: tuple[str, ...]
    n_primary: int
    options: tuple[tuple[int, ...], ...]

    def __post_init__(self):
        if len(set(self.items)) != len(self.items):
            raise ValueError("Item-Namen müssen verschieden sein")
        if not 0 <= self.n_primary <= len(self.items):
            raise ValueError(f"n_primary = {self.n_primary} passt nicht zu {len(self.items)} Items")
        for number, option in enumerate(self.options):
            if len(set(option)) != len(option):
                raise ValueError(f"Option {number} nennt ein Item doppelt")
            if any(not 0 <= i < len(self.items) for i in option):
                raise ValueError(f"Option {number} nennt ein unbekanntes Item")
            if not any(i < self.n_primary for i in option):
                raise ValueError(f"Option {number} enthält kein primäres Item")

    @property
    def n_items(self) -> int:
        return len(self.items)

    @property
    def n_options(self) -> int:
        return len(self.options)


def make_problem(primary: Sequence[str], secondary: Sequence[str] = (), options: Sequence[Sequence[str]] = ()) -> Problem:
    """Baut ein Problem aus Namen; die Optionen behalten ihre Reihenfolge, die Items je Option werden nach Nummer sortiert."""
    items = tuple(primary) + tuple(secondary)
    number = {name: i for i, name in enumerate(items)}
    return Problem(items, len(primary), tuple(tuple(sorted(number[name] for name in option)) for option in options))


def is_exact_cover(problem: Problem, selection: Sequence[int]) -> bool:
    """Unabhängiger Prüfer (zählt Vorkommen, keine Bitmasken): jede Option einmal, primäre Items genau einmal,
    sekundäre höchstens einmal."""
    if len(set(selection)) != len(selection) or any(not 0 <= o < problem.n_options for o in selection):
        return False
    count = [0] * problem.n_items
    for o in selection:
        for i in problem.options[o]:
            count[i] += 1
    return all(c == 1 for c in count[:problem.n_primary]) and all(c <= 1 for c in count[problem.n_primary:])


# ------------------------------------------------------------------------------------------------------- Masken und Zustand

class Masks(NamedTuple):
    """Vorberechnete Bitmasken eines Problems."""

    lists: tuple[int, ...]      # je Item: die Optionen, die es enthalten (Bit o)
    conflicts: tuple[int, ...]  # je Option: alle Optionen mit gemeinsamem Item, sie selbst eingeschlossen
    covers: tuple[int, ...]     # je Option: ihre Items (Bit i)
    primary: int                # die primären Items (Bit i)
    all_options: int


def build_masks(problem: Problem) -> Masks:
    lists = [0] * problem.n_items
    for o, option in enumerate(problem.options):
        for i in option:
            lists[i] |= 1 << o
    conflicts, covers = [], []
    for option in problem.options:
        conflict = cover = 0
        for i in option:
            conflict |= lists[i]
            cover |= 1 << i
        conflicts.append(conflict)
        covers.append(cover)
    return Masks(tuple(lists), tuple(conflicts), tuple(covers), (1 << problem.n_primary) - 1, (1 << problem.n_options) - 1)


class State(NamedTuple):
    active: int   # noch wählbare Optionen
    covered: int  # belegte Items


def root_state(masks: Masks) -> State:
    return State(masks.all_options, 0)


def bits(mask: int) -> tuple[int, ...]:
    """Die gesetzten Bit-Nummern in aufsteigender Folge."""
    out = []
    while mask:
        low = mask & -mask
        out.append(low.bit_length() - 1)
        mask ^= low
    return tuple(out)


def item_mask(items: Sequence[int] | None) -> int | None:
    """Menge wählbarer Items als Bitmaske; None bedeutet „alle primären“."""
    if items is None:
        return None
    mask = 0
    for i in items:
        mask |= 1 << i
    return mask


def is_solved(masks: Masks, state: State) -> bool:
    return state.covered & masks.primary == masks.primary


def open_items(masks: Masks, state: State) -> int:
    """Die offenen primären Items als Bitmaske."""
    return masks.primary & ~state.covered


def list_length(masks: Masks, state: State, item: int) -> int:
    return (masks.lists[item] & state.active).bit_count()


def candidates(masks: Masks, state: State, item: int) -> tuple[int, ...]:
    """Die noch wählbaren Optionen mit `item`, in Nummernfolge."""
    return bits(masks.lists[item] & state.active)


def apply_option(masks: Masks, state: State, option: int) -> State:
    """Option setzen: ihre Items zudecken und alle Optionen streichen, die eines davon enthalten (auch sie selbst).
    Zurücknehmen heißt, den alten Zustand wiederzuverwenden; er bleibt unverändert."""
    return State(state.active & ~masks.conflicts[option], state.covered | masks.covers[option])


# ------------------------------------------------------------------------------------------------------------- Wahlregeln

# Eine Wahlregel bekommt (masks, state, allowed) mit allowed != 0 und gibt (Item, Länge seiner Liste) zurück.
Rule = Callable[[Masks, State, int], "tuple[int, int]"]


def choose_smallest(masks: Masks, state: State, allowed: int) -> tuple[int, int]:
    """Standardregel: kleinste Liste, bei Gleichstand die kleinste Item-Nummer (bei Länge 0 sofort fertig)."""
    best, best_length = -1, None
    while allowed:
        low = allowed & -allowed
        allowed ^= low
        i = low.bit_length() - 1
        length = (masks.lists[i] & state.active).bit_count()
        if best_length is None or length < best_length:
            best, best_length = i, length
            if length == 0:
                break
    return best, best_length


def choose_first(masks: Masks, state: State, allowed: int) -> tuple[int, int]:
    """Feste Item-Folge: das offene Item mit der kleinsten Nummer, unabhängig von der Länge seiner Liste."""
    i = (allowed & -allowed).bit_length() - 1
    return i, (masks.lists[i] & state.active).bit_count()


RULES: dict[str, Rule] = {"smallest": choose_smallest, "first": choose_first}


def resolve_rule(rule: str | Rule) -> Rule:
    return RULES[rule] if isinstance(rule, str) else rule


def choose_item(masks: Masks, state: State, rule: str | Rule = "smallest", branch_mask: int | None = None) -> tuple[int, int]:
    """Wendet die Regel auf die offenen primären Items aus `branch_mask` an. Ist keines davon offen, wählt die Regel unter
    allen offenen primären Items (sonst gingen Lösungen verloren). Items außerhalb werden vorher nicht auf Leere geprüft."""
    still_open = open_items(masks, state)
    if not still_open:
        raise ValueError("kein primäres Item offen: der Zustand ist schon eine Lösung")
    allowed = still_open if branch_mask is None else (still_open & branch_mask or still_open)
    return resolve_rule(rule)(masks, state, allowed)


def classify(length: int) -> str:
    """Der Fall eines Zustands nach der Länge der gewählten Liste."""
    if length < 0:
        raise ValueError("eine Länge ist nie negativ")
    return DEAD if length == 0 else FORCED if length == 1 else BRANCH


# ----------------------------------------------------------------------------------------------------------------- Suche

@dataclass(frozen=True)
class Result:
    """Zählergebnis einer Suche. Zustände = Knoten + 1 = Sackgassen + erzwungen + Verzweigungen + Lösungen
    (auch nach einem Abbruch am Knotenbudget; dann sind alle Zahlen Untergrenzen)."""

    nodes: int
    solutions: int
    dead_ends: int
    forced: int
    branchings: int
    max_depth: int
    aborted: bool                          # Knotenbudget erreicht: nicht zu Ende gesucht
    first_solution_nodes: int | None       # Knoten bis zur ersten Lösung; None: keine gefunden
    found: tuple[tuple[int, ...], ...]     # bis zu `store_limit` Lösungen als sortierte Options-Tupel, in Fundreihenfolge

    @property
    def states(self) -> int:
        return self.dead_ends + self.forced + self.branchings + self.solutions

    def share(self, kind: str) -> float:
        """Anteil eines Falls an allen Zuständen."""
        number = {DEAD: self.dead_ends, FORCED: self.forced, BRANCH: self.branchings, SOLUTION: self.solutions}[kind]
        return number / self.states if self.states else 0.0


class Stop(Exception):
    """Bricht eine Suche ab (Knotenbudget oder „nur die erste Lösung“)."""


class Counter:
    """Zählstände einer Suche; auch die Fassungen mit anderer Datenstruktur benutzen sie."""

    def __init__(self, node_budget: int | None = None, first_only: bool = False, store_limit: int | None = 0):
        self.node_budget, self.first_only, self.store_limit = node_budget, first_only, store_limit
        self.nodes = self.solutions = self.dead_ends = self.forced = self.branchings = self.max_depth = 0
        self.aborted = False
        self.first_solution_nodes: int | None = None
        self.found: list[tuple[int, ...]] = []

    def state(self, length: int) -> None:
        kind = classify(length)
        if kind == DEAD:
            self.dead_ends += 1
        elif kind == FORCED:
            self.forced += 1
        else:
            self.branchings += 1

    def solution(self, chosen: Sequence[int]) -> None:
        self.solutions += 1
        if self.first_solution_nodes is None:
            self.first_solution_nodes = self.nodes
        if self.store_limit is None or len(self.found) < self.store_limit:
            self.found.append(tuple(sorted(chosen)))
        if self.first_only:
            raise Stop

    def node(self, depth: int) -> None:
        """Vor dem Setzen einer Option; `depth` ist die Tiefe danach."""
        if self.node_budget is not None and self.nodes >= self.node_budget:
            self.aborted = True
            raise Stop
        self.nodes += 1
        if depth > self.max_depth:
            self.max_depth = depth

    def result(self) -> Result:
        return Result(self.nodes, self.solutions, self.dead_ends, self.forced, self.branchings, self.max_depth,
                      self.aborted, self.first_solution_nodes, tuple(self.found))


def solve(problem: Problem, rule: str | Rule = "smallest", branch_items: Sequence[int] | None = None,
          node_budget: int | None = None, first_only: bool = False, store_limit: int | None = 0) -> Result:
    """Algorithmus X (nur Zusammensetzen der Einheiten). `branch_items`: die wählbaren Items (None: alle primären);
    `node_budget`: höchstens so viele Knoten; `store_limit`: so viele Lösungen aufheben (None: alle)."""
    masks = build_masks(problem)
    choose = resolve_rule(rule)
    branch = item_mask(branch_items)
    counter = Counter(node_budget, first_only, store_limit)
    chosen: list[int] = []

    def visit(state: State) -> None:
        if is_solved(masks, state):
            counter.solution(chosen)
            return
        item, length = choose_item(masks, state, choose, branch)
        counter.state(length)
        if not length:
            return
        for option in candidates(masks, state, item):
            counter.node(len(chosen) + 1)
            chosen.append(option)
            visit(apply_option(masks, state, option))
            chosen.pop()

    try:
        visit(root_state(masks))
    except Stop:
        pass
    return counter.result()


# ------------------------------------------------------------------------------------------------ Aufzeichnung (Schritt-Ansicht)

@dataclass(frozen=True)
class Frame:
    """Ein besuchter Zustand in Besuchsreihenfolge (Nummer ab 1; die Wurzel ist Nummer 1)."""

    number: int
    parent: int | None           # Nummer des Elternzustands
    via: int | None              # die Option, die vom Elternzustand hierher führt
    chosen: tuple[int, ...]      # gesetzte Optionen in Setzreihenfolge
    state: State
    item: int | None             # gewähltes Item (None bei einer Lösung)
    length: int | None           # Länge seiner Liste
    kind: str                    # DEAD, FORCED, BRANCH oder SOLUTION
    options: tuple[int, ...]     # die Optionen, die dieser Zustand nacheinander probiert

    @property
    def depth(self) -> int:
        return len(self.chosen)


@dataclass(frozen=True)
class Trace:
    frames: tuple[Frame, ...]
    truncated: bool              # nach `max_frames` Zuständen abgebrochen


def trace(problem: Problem, rule: str | Rule = "smallest", branch_items: Sequence[int] | None = None,
          max_frames: int = 2000) -> Trace:
    """Dieselbe Suche wie `solve`, zeichnet aber jeden Zustand auf (nur für kleine Aufgaben: `max_frames`)."""
    masks = build_masks(problem)
    choose = resolve_rule(rule)
    branch = item_mask(branch_items)
    frames: list[Frame] = []

    def visit(state: State, chosen: tuple[int, ...], parent: int | None, via: int | None) -> None:
        if len(frames) >= max_frames:
            raise Stop
        number = len(frames) + 1
        if is_solved(masks, state):
            frames.append(Frame(number, parent, via, chosen, state, None, None, SOLUTION, ()))
            return
        item, length = choose_item(masks, state, choose, branch)
        options = candidates(masks, state, item)
        frames.append(Frame(number, parent, via, chosen, state, item, length, classify(length), options))
        for option in options:
            visit(apply_option(masks, state, option), chosen + (option,), number, option)

    truncated = False
    try:
        visit(root_state(masks), (), None, None)
    except Stop:
        truncated = True
    return Trace(tuple(frames), truncated)


class Step(NamedTuple):
    """Eine Zeile des Ablaufs: entweder eine gesetzte Option oder eine Sackgasse (option = None)."""

    depth: int
    item: int
    length: int
    kind: str
    option: int | None


def trace_steps(record: Trace) -> tuple[Step, ...]:
    """Der Ablauf als Zeilen (wie beim Rechnen von Hand): jede gesetzte Option einmal, jede Sackgasse einmal."""
    rows = []
    for frame in record.frames:
        if frame.parent is not None:
            parent = record.frames[frame.parent - 1]
            rows.append(Step(parent.depth, parent.item, parent.length, parent.kind, frame.via))
        if frame.kind == DEAD:
            rows.append(Step(frame.depth, frame.item, 0, DEAD, None))
    return tuple(rows)
