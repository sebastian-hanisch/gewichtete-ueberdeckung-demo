"""Die Tabellenzeilen des README, aus den vorgerechneten Zählungen gebildet. test_claims.py prüft, dass genau diese Zeilen
im README stehen; so kann keine Tabelle still veralten."""

import gwu_evaluation as E

LADDER_COLUMNS = ("teilkosten", "anteil", "wurzel", "beide", "lp", "lp_faul", "lp_stopp", "lp_faul_stopp")


def cell(block) -> str:
    text = E.fmt_med(E.med(block["nodes"]))
    if any(block["lps"]):
        text += f" ({E.fmt_med(E.med(block['lps']))})"
    if sum(block["aborted"]):
        text += f", {sum(block['aborted'])} abgebrochen"
    return text


def ladder_rows(t):
    rows = []
    for n in ("9", "12", "15", "18"):
        row = t["ladder"][n]
        cells = [cell(row[k]) if k in row else "nicht gerechnet" for k in LADDER_COLUMNS]
        rows.append(f"| {n} | {E.fmt_int(row['options'])} | " + " | ".join(cells) + " |")
    return rows


def depth_rows(t):
    entries = [("nur Anteilsschranke", t["ladder"]["15"]["anteil"])] + [
        (f"LP an Zuständen mit Tiefe unter {d}", t["depth"][f"d{d}"]) for d in (1, 2, 3, 4, 5)] + [
        ("LP an jedem Zustand", t["ladder"]["15"]["lp"]), ("LP faul", t["ladder"]["15"]["lp_faul"])]
    return [f"| {label} | {E.fmt_med(E.med(b['nodes']))} | {E.fmt_med(E.med(b['lps']))} |" for label, b in entries]


START_LABELS = {"anteil": "Anteil", "wurzel": "Wurzelpreise", "lp": "LP an jedem Zustand", "lp_stopp": "LP mit Ganzzahl-Stopp",
                "lp_faul_stopp": "LP faul mit Ganzzahl-Stopp"}


def start_rows(t):
    rows = []
    for key, label in START_LABELS.items():
        block = t["start"][key]
        rows.append(f"| {label} | " + " | ".join(E.fmt_med(E.med(block[s]["nodes"])) for s in ("keine", "gierig", "optimum")) + " |")
    return rows


def order_rows(t):
    rows = []
    for key in ("anteil", "wurzel", "lp"):
        block = t["order"][key]
        rows.append(f"| {START_LABELS[key]} | " + " | ".join(E.fmt_med(E.med(block[o]["nodes"])) for o in ("nummer", "kosten", "reduziert")) + " |")
    return rows


INTEGRAL_LABELS = {
    "touren9": "Touren bis 3 Kunden, 9 Kunden", "touren12": "Touren bis 3 Kunden, 12 Kunden",
    "touren15": "Touren bis 3 Kunden, 15 Kunden", "touren18": "Touren bis 3 Kunden, 18 Kunden",
    "zweier15": "Touren bis 2 Kunden, 15 Kunden", "zufall24": "Zufallskosten, 24 Items",
    "intervalle24": "Intervalle, 24 Items", "umnummeriert24": "Intervalle, Items umnummeriert",
    "luecke1": "Intervalle + 1 Option mit Lücke", "luecke2": "Intervalle + 2 Optionen mit Lücke",
    "luecke4": "Intervalle + 4 Optionen mit Lücke", "luecke8": "Intervalle + 8 Optionen mit Lücke",
    "luecke16": "Intervalle + 16 Optionen mit Lücke", "luecke32": "Intervalle + 32 Optionen mit Lücke",
}


def integral_rows(t):
    rows = []
    for key, label in INTEGRAL_LABELS.items():
        r = t["integrality"][key]
        if r["fractional"]:
            gaps = f"{E.fmt_pct(r['gap_median'], 2)} / {E.fmt_pct(r['gap_max'], 2)}"
        else:
            gaps = "-"
        rows.append(f"| {label} | {r['integral']} von {r['runs']} | {gaps} |")
    return rows


RF_LABELS = {"touren12": "Touren, 12 Kunden", "touren15": "Touren, 15 Kunden", "touren18": "Touren, 18 Kunden",
             "zufall24": "Zufallskosten, 24 Items", "intervalle24": "Intervalle, 24 Items"}


def rf_rows(t):
    rows = []
    for key, label in RF_LABELS.items():
        block = t["ryan_foster"][key]
        cells = [f"{E.fmt_med(E.med(block[k]['lps']))} / {E.fmt_int(max(block[k]['lps']))}" for k in
                 ("item_lp_stopp", "item_faul_stopp", "rf")]
        fewer_lazy, more_lazy, fewer_full, runs = E.rf_counts(block)
        rows.append(f"| {label} | " + " | ".join(cells) + f" | {fewer_lazy} / {runs - fewer_lazy - more_lazy} / {more_lazy} | "
                    f"{fewer_full} von {runs} |")
    return rows


HAND_ROWS = (("ohne Kürzen", "keine", False), ("Teilkosten", "teilkosten", False), ("Anteilsschranke", "anteil", False),
             ("Wurzel-Dualpreise", "wurzel", False), ("LP an jedem Zustand", "lp", False),
             ("LP mit Ganzzahl-Stopp", "lp", True), ("LP faul", "lp_faul", False), ("LP faul mit Ganzzahl-Stopp", "lp_faul", True))


def hand_rows():
    import gwu_instanzen as I
    import gwu_suche as S

    ring = I.fuenferring()
    rows = []
    for label, bound, stop in HAND_ROWS:
        cells = []
        for order in ("nummer", "kosten"):
            r = S.suche(ring, bound, order, ganz_stopp=stop)
            cells.append(f"{r.knoten} / {r.lps}")
        rows.append(f"| {label} | " + " | ".join(cells) + " |")
    return rows


def all_rows(t):
    return (ladder_rows(t) + depth_rows(t) + start_rows(t) + order_rows(t) + integral_rows(t) + rf_rows(t) + hand_rows())
