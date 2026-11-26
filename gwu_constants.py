"""Konstanten: Familien, Regler-Grenzen, Rechengrenzen, Farben und Presets."""

from pathlib import Path

TABLES_PATH = Path(__file__).resolve().parent / "gwu_tables.json"

# --------------------------------------------------------------------------------------------------------------- Instanzen

FAMILY_LABELS = {
    "ring": "Fünferring (Handbeispiel)",
    "touren": "Touren bis 3 Kunden",
    "zweier": "Touren bis 2 Kunden",
    "intervalle": "Intervalle (24 Items)",
    "luecke": "Intervalle mit Lücken (24 Items)",
    "zufall": "Zufallskosten (24 Items, 144 Optionen)",
}
TOUR_FAMILIES = ("touren", "zweier")
# n der Tourfamilien. Am Maximum (575 Optionen) dauert die LP an jedem Zustand bis etwa 2,5 Sekunden.
N_MIN, N_MAX, DEFAULT_N = 6, 15, 12
GAP_CHOICES = (1, 2, 4, 8, 16, 32)
DEFAULT_GAPS = 1
SEED_MAX, DEFAULT_SEED = 999_999, 1
N_FIXED = 24                    # Items der Familien Intervalle, Lücken, Zufallskosten
RANDOM_OPTIONS = 120            # zufällige Optionen der Familie Zufallskosten (dazu 24 Einzeloptionen)

# ------------------------------------------------------------------------------------------------------------- Verfahren

# Schlüssel -> (Anzeigename, Schranke, Ganzzahl-Stopp, LP-Tiefe)
METHODS = {
    "faul_stopp": ("LP faul mit Ganzzahl-Stopp", "lp_faul", True, None),
    "faul": ("LP faul", "lp_faul", False, None),
    "lp": ("LP an jedem Zustand", "lp", False, None),
    "beide": ("Maximum aus Anteil und Wurzelpreisen", "beide", False, None),
    "wurzel": ("Wurzel-Dualpreise", "wurzel", False, None),
    "anteil": ("Anteilsschranke", "anteil", False, None),
    "rf": ("Ryan-Foster mit LP", None, True, None),
}
DEFAULT_METHOD = "faul_stopp"
ORDER_LABELS = {"kosten": "Kosten je Item", "nummer": "Optionsnummer", "reduziert": "reduzierte Kosten (Wurzel)"}

# Live-Knotenlimit: darüber meldet die App „abgebrochen“ statt eines Optimums.
LIVE_NODE_LIMIT = 250_000
LIVE_RF_LIMIT = 3_000
PARTIAL_COST_MAX_N = 11          # Teilkosten live nur bis 11 Kunden (bei 12 bis etwa 3 Sekunden je Instanz)
MAX_TREE_STATES = 150            # größere Suchbäume zeigt Experiment 6 als Zahl der Zustände je Tiefe

# Experiment 1
E1_BOUNDS = {
    "keine": ("ohne Kürzen", "keine", False, None),
    "teilkosten": ("Teilkosten", "teilkosten", False, None),
    "anteil": ("Anteilsschranke", "anteil", False, None),
    "wurzel": ("Wurzel-Dualpreise", "wurzel", False, None),
    "beide": ("Maximum aus beiden", "beide", False, None),
    "lp": ("LP an jedem Zustand", "lp", False, None),
    "lp_stopp": ("LP mit Ganzzahl-Stopp", "lp", True, None),
    "faul": ("LP faul", "lp_faul", False, None),
}
E1_DEFAULT_BOUND = "wurzel"

# Experiment 3
E3_STRATEGIES = {
    "faul": "faul: erst billig, dann LP",
    "d1": "LP nur an der Wurzel (Tiefe unter 1)",
    "d2": "LP bis Tiefe unter 2",
    "d3": "LP bis Tiefe unter 3",
    "d4": "LP bis Tiefe unter 4",
    "d5": "LP bis Tiefe unter 5",
}

# Experiment 4
E4_BOUNDS = {"anteil": ("Anteilsschranke", "anteil"), "wurzel": ("Wurzel-Dualpreise", "wurzel"),
             "lp": ("LP (faul gerechnet, gleicher Baum)", "lp_faul")}
E4_STARTS = {"keine": "keine Startlösung", "gierig": "gierige Startlösung", "optimum": "Optimum von Anfang an bekannt"}

# --------------------------------------------------------------------------------------------------------- Messreihen

LADDER_NS = (9, 12, 15, 18)
LADDER_SEEDS = tuple(range(1, 11))
LADDER_NODE_LIMIT = 3_000_000
INTEGRAL_SEEDS = tuple(range(1, 101))
LIMIT_N = 21                      # nur vorgerechnet

# ----------------------------------------------------------------------------------------------------------------- Farben

COLOR_CHOSEN = "#2F6B65"
COLOR_FRACTION = "#d9822b"
COLOR_OTHER = "rgba(150,150,150,0.45)"
COLOR_LINE = "#4c78a8"
COLOR_DEPOT = "#333333"
STATUS_COLORS = {
    "verzweigt": "#4c78a8",
    "geschnitten": "#c44e52",
    "lp_unzulaessig": "#8c564b",
    "sackgasse": "#9d9d9d",
    "loesung_neu": "#2F6B65",
    "loesung_nicht_besser": "#9ac7a0",
    "ganzzahlig": "#e0a800",
    "ohne_spalte": "#9d9d9d",
}
STATUS_LABELS = {
    "verzweigt": "verzweigt",
    "geschnitten": "gekürzt",
    "lp_unzulaessig": "LP unzulässig",
    "sackgasse": "Sackgasse",
    "loesung_neu": "neue beste Lösung",
    "loesung_nicht_besser": "Lösung, nicht besser",
    "ganzzahlig": "LP ganzzahlig",
    "ohne_spalte": "Item ohne Option",
}

# --------------------------------------------------------------------------------------------------------------- Presets

_BASE = {"familie": "touren", "n": DEFAULT_N, "gaps": DEFAULT_GAPS, "seed": DEFAULT_SEED, "verfahren": DEFAULT_METHOD,
         "e1_bound": E1_DEFAULT_BOUND, "e1_order": "kosten", "e1_step": 1, "e2_view": "beide", "e3_strategy": "faul",
         "e3_stop": False, "e4_bound": "wurzel", "e4_order": "kosten", "e4_start": "gierig"}


def _preset(**changes):
    return {**_BASE, **changes}


PRESETS = {
    "Touren, 12 Kunden": _preset(),
    "Fünferring (Handbeispiel)": _preset(familie="ring", verfahren="wurzel"),
    "Touren, 15 Kunden": _preset(n=15),
    "Intervalle": _preset(familie="intervalle"),
    "Intervalle mit einer Lücke": _preset(familie="luecke"),
    "Nur Zweiertouren": _preset(familie="zweier", n=15),
}
PRESET_HELP = {
    "Touren, 12 Kunden": "Ausgedachte Touren mit höchstens 3 Kunden, 298 Optionen.",
    "Fünferring (Handbeispiel)": "Fünf Items, zehn Optionen: LP-Wert 20, billigste exakte Überdeckung 21.",
    "Touren, 15 Kunden": "575 Optionen; eine neue Instanz rechnet hier einige Sekunden.",
    "Intervalle": "Jede Option ist ein Abschnitt der Item-Folge: die LP ist hier immer ganzzahlig (Satz).",
    "Intervalle mit einer Lücke": "Eine zusätzliche Option aus zwei nicht benachbarten Items; die Garantie gilt dann nicht mehr.",
    "Nur Zweiertouren": "Touren mit höchstens 2 Kunden: In 88 von 100 vorgerechneten Instanzen mit 15 Kunden ist die LP-Ecke gebrochen.",
}
