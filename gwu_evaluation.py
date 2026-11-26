"""Zahlformate, Kennzahlen aus den vorgerechneten Tabellen und die Verdikte als reine Funktionen (Art, Text).

Jedes Verdikt bekommt fertige Zahlen und entscheidet nur daraus; es gibt keinen fest verdrahteten Siegersatz. Ein Fall ohne
Wirkung wird als solcher gemeldet."""

from __future__ import annotations

import math
import statistics

# ---------------------------------------------------------------------------------------------------------------- Formate


def fmt_int(value) -> str:
    if value is None or value == math.inf:
        return "–"
    return f"{int(round(value)):,}".replace(",", " ")


def fmt_dec(value, digits: int = 1) -> str:
    if value is None or value == math.inf:
        return "–"
    text = f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")
    return text


def fmt_val(value) -> str:
    """Kosten oder LP-Wert: ganzzahlig ohne Nachkommastellen, sonst mit bis zu zwei."""
    if value is None or value == math.inf:
        return "–"
    if abs(value - round(value)) < 1e-6:
        return fmt_int(round(value))
    return fmt_dec(value, 2).rstrip("0").rstrip(",")


def fmt_med(value) -> str:
    """Median einer Zählung: halbe Werte mit ,5."""
    return fmt_int(value) if float(value).is_integer() else fmt_dec(value, 1)


def fmt_pct(share, digits: int = 1) -> str:
    return fmt_dec(100.0 * share, digits) + " %"


def lps_word(number: int) -> str:
    return "1 LP" if number == 1 else f"{fmt_int(number)} LPs"


def nodes_word(number: int) -> str:
    return "1 Knoten" if number == 1 else f"{fmt_int(number)} Knoten"


def gap(optimum: float, bound: float) -> float:
    """Lücke in Prozent des Optimums (Anteil); ohne zulässige Lösung oder bei Optimum 0 gibt es keine."""
    if optimum in (0, math.inf) or bound == math.inf:
        return 0.0
    return (optimum - bound) / optimum


def med(values) -> float:
    return statistics.median(values)


# ------------------------------------------------------------------------------------------------- Auswertung der Tabellen

def ladder_median(tables, n: int, key: str, field: str = "nodes") -> float:
    return med(tables["ladder"][str(n)][key][field])


def aborted_count(block) -> int:
    return sum(block["aborted"])


def lazy_savings(tables) -> tuple[float, float]:
    """Kleinster und größter Anteil eingesparter LPs der faulen Fassung gegen die LP an jedem Zustand über alle Instanzen der
    Leiter (n = 9 bis 18)."""
    shares = []
    for row in tables["ladder"].values():
        shares += [1 - lazy / full for full, lazy in zip(row["lp"]["lps"], row["lp_faul"]["lps"])]
    return min(shares), max(shares)


def count_fewer(a, b) -> int:
    """In wie vielen Instanzen ist a echt kleiner als b?"""
    return sum(x < y for x, y in zip(a, b))


def factor_range(a, b) -> tuple[float, float, float]:
    """a/b je Instanz: (kleinster, Median, größter)."""
    factors = [x / max(1, y) for x, y in zip(a, b)]
    return min(factors), med(factors), max(factors)


# --------------------------------------------------------------------------------------------------------------- Verdikte

def verdict_main(method_label: str, optimum: float, root_value: float, root_integral: bool, found: float, nodes: int,
                 lps: int, aborted: bool, node_unit: str = "Knoten") -> tuple[str, str]:
    """Hauptansicht: Optimum, LP an der Wurzel, Aufwand des gewählten Verfahrens."""
    effort = f"{method_label}: {fmt_int(nodes)} {node_unit}, {lps_word(lps)}"
    if aborted:
        best = "noch keine Lösung gefunden" if found == math.inf else f"beste bisher gefundene Auswahl {fmt_val(found)}"
        return "warning", f"{effort}. **Abgebrochen** am Rechenlimit: {best}, ein Optimum ist damit nicht bewiesen."
    if optimum == math.inf:
        return "error", f"Keine zulässige Lösung: Es gibt keine exakte Überdeckung. {effort}."
    start = f"Billigste exakte Überdeckung: **{fmt_val(optimum)}**. LP-Wert der Wurzel {fmt_val(root_value)}"
    if root_integral:
        return "success", f"{start}, die LP-Lösung ist dort schon ganzzahlig. {effort}."
    return "info", (f"{start}, die LP-Lösung ist gebrochen (Lücke {fmt_pct(gap(optimum, root_value), 2)} des Optimums). "
                    f"{effort}.")


def verdict_hand(lp_value: float, optimum: float, nodes: dict[str, int], bound: str, order_label: str) -> tuple[str, str]:
    """Experiment 1: Anteil gegen Wurzelpreise am Handbeispiel; bei Wurzelpreisen zusätzlich die Regel über reduzierte Kosten."""
    a, w = nodes["anteil"], nodes["wurzel"]
    if a < w:
        compare = f"Hier braucht die Anteilsschranke **weniger** Knoten ({fmt_int(a)}) als die Wurzel-Dualpreise ({fmt_int(w)})."
    elif a > w:
        compare = f"Hier braucht die Anteilsschranke **mehr** Knoten ({fmt_int(a)}) als die Wurzel-Dualpreise ({fmt_int(w)})."
    else:
        compare = f"Hier brauchen Anteilsschranke und Wurzel-Dualpreise gleich viele Knoten ({fmt_int(a)})."
    text = f"LP-Wert {fmt_val(lp_value)}, billigste Lösung {fmt_val(optimum)}. Optionen nach {order_label}: {compare}"
    if bound == "wurzel":
        slack = math.ceil(optimum - 1 - lp_value - 1e-6)
        text += (f" Mit Wurzelpreisen gilt: Kosten plus Schranke = LP-Wert plus Summe der reduzierten Kosten der gesetzten "
                 f"Optionen. Sobald {fmt_val(optimum)} bekannt ist, wird deshalb jeder Zustand, der noch verzweigen müsste, "
                 f"gekürzt, wenn diese Summe größer als {fmt_val(slack)} ist.")
    return "info", text


def verdict_ladder(rows: dict[str, tuple[int, int, bool]]) -> tuple[str, str]:
    """Experiment 2: die Stufen auf dieser Instanz. rows: Stufe -> (Knoten, LPs, abgebrochen)."""

    def word(stage):
        number, _, aborted = rows[stage]
        return ("mindestens " if aborted else "") + nodes_word(number)

    full_nodes, full_lps, full_aborted = rows["lp"]
    text = (f"Diese Instanz: Anteil {word('anteil')}, Wurzelpreise {word('wurzel')} und {lps_word(rows['wurzel'][1])}, "
            f"LP an jedem Zustand {word('lp')} und {lps_word(full_lps)}.")
    anteil_nodes, wurzel_nodes = rows["anteil"][0], rows["wurzel"][0]
    if not rows["anteil"][2] and not rows["wurzel"][2] and anteil_nodes < wurzel_nodes:
        text += " Ausnahme von der üblichen Folge dieser Messreihe: Hier braucht die Anteilsschranke weniger Knoten als die Wurzelpreise."
    elif not rows["anteil"][2] and anteil_nodes == wurzel_nodes:
        text += " Anteil und Wurzelpreise brauchen hier gleich viele Knoten."
    if rows["anteil"][2] or full_aborted:
        return "warning", text + " Mindestens eine Stufe wurde am Rechenlimit abgebrochen."
    return "info", text


def verdict_lazy(strategy: str, stop: bool, full: tuple[int, int], chosen: tuple[int, int], same_tree: bool,
                 aborted: bool) -> tuple[str, str]:
    """Experiment 3: full und chosen sind (Knoten, LPs) der LP an jedem Zustand bzw. der gewählten Strategie, beide mit
    demselben Ganzzahl-Stopp. same_tree: gleiche Zustände in gleicher Folge."""
    suffix = " (beide mit Ganzzahl-Stopp)" if stop else ""
    if aborted:
        return "warning", "Mindestens ein Lauf wurde am Rechenlimit abgebrochen: kein Vergleich."
    if strategy == "faul":
        if not same_tree or chosen[0] != full[0]:
            return "error", ("Widerspruch: Die faule Fassung hat hier nicht denselben Baum wie die LP an jedem Zustand. "
                             "Das darf nach dem Beweis nicht vorkommen (Rechenfehler?).")
        if chosen[1] >= full[1]:
            return "info", (f"Faul: derselbe Baum wie die LP an jedem Zustand{suffix} ({nodes_word(full[0])}). Eingespart wird "
                            f"hier keine LP: beide lösen {lps_word(full[1])}.")
        return "success", (f"Faul: derselbe Baum wie die LP an jedem Zustand{suffix} ({nodes_word(full[0])}), "
                           f"{fmt_int(chosen[1])} statt {lps_word(full[1])}.")
    text = (f"LP nur bis Tiefe unter {strategy[1:]}{suffix}: {nodes_word(chosen[0])} und {lps_word(chosen[1])}; die LP an jedem "
            f"Zustand braucht {nodes_word(full[0])} und {lps_word(full[1])}.")
    if chosen == full:
        return "info", text + " Auf dieser Instanz ändert die Tiefengrenze nichts."
    return "info", text


def verdict_start(optimum: float, greedy: float, nodes_none: int, nodes_greedy: int, nodes_optimum: int, bound_label: str,
                  aborted: bool) -> tuple[str, str]:
    """Experiment 4: was eine gute erste Lösung spart."""
    if aborted:
        return "warning", "Mindestens ein Lauf wurde am Rechenlimit abgebrochen: kein Vergleich."
    if greedy == math.inf:
        start_text = "Die gierige Regel endet hier in einer Sackgasse und liefert keine Startlösung."
    elif greedy == optimum:
        start_text = "Die gierige Lösung ist hier schon das Optimum."
    else:
        start_text = f"Die gierige Lösung ({fmt_val(greedy)}) liegt {fmt_pct(greedy / optimum - 1)} über dem Optimum ({fmt_val(optimum)})."
    saved = nodes_none - nodes_greedy
    if saved <= 0:
        effect = f"Sie spart keinen Knoten ({nodes_word(nodes_none)} ohne und mit ihr)."
    else:
        effect = f"Sie spart {fmt_int(saved)} von {nodes_word(nodes_none)} ({fmt_pct(saved / nodes_none)})."
    proof = (f"Wäre das Optimum von Anfang an bekannt, blieben {nodes_word(nodes_optimum)} für den Beweis, dass es nichts "
             f"Billigeres gibt ({bound_label}).")
    kind = "info" if saved > 0 or greedy == optimum else "warning"
    return kind, f"{start_text} {effect} {proof}"


def verdict_integral(integral: bool, value: float, optimum: float, fractional: int, frozen_count: int | None,
                     frozen_runs: int | None, interval_theorem: bool) -> tuple[str, str]:
    """Experiment 5: ist die Wurzel-LP dieser Instanz ganzzahlig? frozen_*: Zählung der Familie aus den Tabellen."""
    if value == math.inf:
        return "error", "Die LP ist unzulässig: Es gibt keine exakte Überdeckung."
    if integral:
        text = f"Die LP-Ecke dieser Instanz ist **ganzzahlig** (LP-Wert {fmt_val(value)} = Optimum {fmt_val(optimum)})."
        kind = "success"
    else:
        text = (f"Die LP-Ecke dieser Instanz ist **gebrochen**: {fmt_int(fractional)} Optionen mit einem Wert zwischen 0 und 1, "
                f"LP-Wert {fmt_val(value)}, Optimum {fmt_val(optimum)} (Lücke {fmt_pct(gap(optimum, value), 2)}).")
        kind = "warning"
    if interval_theorem:
        text += (" Hier ist das kein Zufall: Jede Option ist ein Intervall in einer gemeinsamen Item-Folge, und dann ist die "
                 "LP-Ecke immer ganzzahlig (Satz).")
    if frozen_count is not None:
        text += f" In der vorgerechneten Reihe dieser Familie war die Wurzel-Ecke in {frozen_count} von {frozen_runs} Instanzen ganzzahlig."
    return kind, text + (" Garantiert ist Ganzzahligkeit durch die Struktur der Matrix (etwa total unimodular); ohne diese "
                         "Garantie hängt sie auch an den Kosten. Am Namen des Problems liegt sie nicht.")


def rf_counts(block: dict) -> tuple[int, int, int, int]:
    """Aus einem Block der Ryan-Foster-Tabelle: Instanzen mit (weniger LPs als faul, mehr als faul, weniger als an jedem
    Zustand) und Zahl der Instanzen."""
    rf, lazy, full = block["rf"]["lps"], block["item_faul_stopp"]["lps"], block["item_lp_stopp"]["lps"]
    return count_fewer(rf, lazy), count_fewer(lazy, rf), count_fewer(rf, full), len(rf)


def verdict_rf(rf_lps: int, item_full_lps: int, item_lazy_lps: int, aborted: bool,
               frozen: tuple[str, int, int, int, int] | None) -> tuple[str, str]:
    """Experiment 6: LPs von Ryan-Foster gegen die Item-Verzweigung (beide mit Ganzzahl-Stopp).
    frozen: (Familienname, weniger LPs als faul, mehr als faul, weniger als an jedem Zustand, Zahl der Instanzen)."""
    if aborted:
        return "warning", "Ein Lauf wurde am Rechenlimit abgebrochen: kein Vergleich."

    def against(other, label):
        if rf_lps < other:
            return f"weniger als {label} ({fmt_int(other)})"
        if rf_lps > other:
            return f"mehr als {label} ({fmt_int(other)})"
        return f"gleich viele wie {label}"

    text = (f"Diese Instanz: Ryan-Foster löst {lps_word(rf_lps)}, {against(item_lazy_lps, 'die faule Item-Verzweigung')} und "
            f"{against(item_full_lps, 'die Item-Verzweigung mit LP an jedem Zustand')}.")
    if frozen is not None:
        name, fewer_lazy, more_lazy, fewer_full, runs = frozen
        text += (f" Vorgerechnet für {name}: gegen die faule Item-Verzweigung weniger LPs in {fewer_lazy}, mehr in {more_lazy}, "
                 f"gleich viele in {runs - fewer_lazy - more_lazy} von {runs} Instanzen; weniger als an jedem Zustand in "
                 f"{fewer_full} von {runs}.")
    kind = "success" if rf_lps < min(item_full_lps, item_lazy_lps) else "info"
    return kind, text + " Die Verzweigungsknoten der beiden Regeln sind verschiedene Einheiten; Zeiten werden nicht verglichen."
