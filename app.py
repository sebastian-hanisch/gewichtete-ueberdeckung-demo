"""Set Partitioning: was eine gute Schranke wert ist - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Gesucht ist die billigste exakte Überdeckung auf einer gegebenen Menge von Optionen. Algorithmus X mit unteren Schranken,
die alle zulässige Dualpreise desselben LP sind: Handbeispiel, Schrankenleiter, faule LP, Startlösung, Ganzzahligkeit der
Wurzel-LP und Ryan-Foster als Gegenregel. Kern: gwu_core.py (Algorithmus X), gwu_suche.py (Branch-and-Bound).

Lauffähig mit: streamlit run app.py
"""

import json
import math

import streamlit as st

import gwu_aufgaben as T
import gwu_constants as C
import gwu_evaluation as E
import gwu_visualization as V
from gwu_core import build_masks, solve
from gwu_layout import dunkles_design, kopf_css
from gwu_pdf_export import build_pdf
from gwu_presets import (bounds, current, init_session_state_defaults, keep_widget, load_permalink_settings, randomize_seed,
                         reset_step, seed_widget, sidebar_presets, sync_query_params)
from gwu_schranken import anteil_je_option, anteil_listen, anteil_preise, reduzierte_kosten
from gwu_suche import gieriger_start, knoten_ohne_kuerzen, suche, wurzel_lp

st.set_page_config(page_title="Set Partitioning – Sebastian Hanisch", layout="wide")

REPO = "https://github.com/sebastian-hanisch/"
PLOT = {"config": {"displayModeBar": False}}
PICTURES = 20_000      # so viele Zustände werden höchstens für Bäume und Baumvergleiche aufgezeichnet


@st.cache_data(show_spinner=False)
def tables():
    return json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def instance(key):
    family, n, seed, gaps = key
    return T.make_instance(family, n, seed, gaps)


# Jeder Lauf hat genau eine Cache-Funktion: Hauptansicht und Experimente teilen sich so ihre Rechnungen. Keine Standardwerte:
# der Cache-Schlüssel entsteht nur aus den übergebenen Argumenten, sonst würde derselbe Lauf zweimal gerechnet.
@st.cache_data(show_spinner=False)
def lp_run(key, bound, stop, depth):
    """LP an jedem Zustand ("lp") oder faul ("lp_faul"), mit aufgezeichneten Zuständen für Bäume und Baumvergleiche."""
    return suche(instance(key), bound, "kosten", ganz_stopp=stop, lp_tiefe=depth, knotenlimit=C.LIVE_NODE_LIMIT,
                 max_bilder=PICTURES)


@st.cache_data(show_spinner=False)
def search_run(key, bound, order, start):
    """Alle übrigen Läufe ohne Aufzeichnung."""
    return suche(instance(key), bound, order, start=start, knotenlimit=C.LIVE_NODE_LIMIT)


@st.cache_data(show_spinner=False)
def partial_cost_run(key):
    return T.run_stage(instance(key), "teilkosten")


@st.cache_data(show_spinner=False)
def rf_run(key):
    return T.run_method(instance(key), "rf", max_pictures=PICTURES)


def method_run(key, method):
    _, bound, stop, _depth = C.METHODS[method]
    if method == "rf":
        return rf_run(key)
    if bound in ("lp", "lp_faul"):
        return lp_run(key, bound, stop, None)
    return search_run(key, bound, "kosten", math.inf)


def stage_run(key, stage):
    if stage == "teilkosten":
        return partial_cost_run(key)
    return method_run(key, stage)


def strategy_run(key, strategy, stop):
    bound, depth = T.depth_strategy(strategy)
    return lp_run(key, bound, stop, depth)


@st.cache_data(show_spinner=False)
def root(key):
    return T.root_summary(instance(key))


@st.cache_data(show_spinner=False)
def hand_run(bound, order, pictures=100):
    _, name, stop, depth = C.E1_BOUNDS[bound]
    return suche(T.make_instance("ring"), name, order, ganz_stopp=stop, lp_tiefe=depth, max_bilder=pictures)


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def instance_text(family, n, seed, gaps, kp):
    parts = [C.FAMILY_LABELS[family]]
    if family in C.TOUR_FAMILIES:
        parts.append(f"{n} Kunden")
    if family == "luecke":
        parts.append(f"{gaps} zusätzliche Optionen mit Lücke")
    if family != "ring":
        parts.append(f"Zufalls-Seed {seed}")
    parts.append(f"{kp.n} Items, {E.fmt_int(kp.m)} Optionen")
    return ", ".join(parts)


def table_family(family, n, gaps):
    """Name der vorgerechneten Reihe zur Ganzzahligkeit, falls es eine passende gibt."""
    data = tables()["integrality"]
    name = {"touren": f"touren{n}", "zweier": f"zweier{n}", "intervalle": "intervalle24", "luecke": f"luecke{gaps}",
            "zufall": "zufall24"}.get(family)
    return name if name in data else None


INTEGRAL_NAMES = {
    "touren9": "Touren bis 3, 9 Kunden", "touren12": "Touren bis 3, 12 Kunden", "touren15": "Touren bis 3, 15 Kunden",
    "touren18": "Touren bis 3, 18 Kunden", "zweier15": "Touren bis 2, 15 Kunden", "zufall24": "Zufallskosten, 24 Items",
    "intervalle24": "Intervalle, 24 Items", "umnummeriert24": "Intervalle, umnummeriert",
    **{f"luecke{k}": f"Intervalle + {k} mit Lücke" for k in C.GAP_CHOICES},
}
RF_NAMES = {"touren12": "Touren, 12 Kunden", "touren15": "Touren, 15 Kunden", "touren18": "Touren, 18 Kunden",
            "zufall24": "Zufallskosten, 24 Items und 120 zufällige Optionen", "intervalle24": "Intervalle, 24 Items"}
LADDER_LABELS = {"teilkosten": "Teilkosten", "anteil": "Anteil", "wurzel": "Wurzelpreise (1 LP)", "beide": "Maximum aus beiden",
                 "faul": "LP faul", "lp": "LP an jedem Zustand"}
VIEW_LABELS = {"anteil": "Anteil", "wurzel": "Wurzelpreise", "beide": "Maximum aus beiden", "lp": "LP an jedem Zustand",
               "lp_faul": "LP faul", "lp_faul_stopp": "LP faul mit Ganzzahl-Stopp"}

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in gwu_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Set Partitioning: was eine gute Schranke wert ist")
st.markdown(
    """
**Set Partitioning** (gewichtete exakte Überdeckung) sucht unter gegebenen Optionen mit Kosten die **billigste** Auswahl, in
der jedes Item genau einmal vorkommt, etwa Touren, die jeden Kunden genau einmal besuchen. Hier sucht **Algorithmus X** mit
**unteren Schranken**, die Zweige abschneiden. Alle Schranken dieser Demo sind **Dualpreise** desselben linearen Programms,
nur unterschiedlich gut und unterschiedlich teuer. Die Touren sind ausgedacht.

Weiter unten: sechs **🔬 Experimente**, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische
Formulierung**.
"""
)

with st.expander("So funktioniert Set Partitioning mit Schranken", expanded=True):
    st.markdown(
        """
**Items** sind die Dinge, die genau einmal vorkommen müssen (hier Kunden oder Positionen), **Optionen** die zulässigen
Bündel (hier Touren) mit ganzzahligen Kosten. So nennt es Knuth; OR-Texte führen Items als **Zeilen** und Optionen als
**Spalten** einer 0/1-Matrix. Die Menge der Optionen ist **gegeben**; neue Optionen werden nicht erzeugt.

1. Sind alle Items gedeckt, ist eine Lösung gefunden; ist sie billiger als die beste bisherige, wird sie gemerkt.
2. Sonst das offene Item mit der **kürzesten Liste** wählbarer Optionen nehmen (Gleichstand: kleinste Nummer). Ist die Liste
   leer, ist das eine **Sackgasse**.
3. Eine **untere Schranke** schätzt, was die offenen Items mindestens noch kosten. Kosten plus Schranke, auf die nächste ganze
   Zahl aufgerundet, schon so teuer wie die beste Lösung: der Zweig wird **gekürzt**.
4. Sonst jede Option der Liste setzen (Reihenfolge: **Kosten je Item**), weitersuchen, zurücknehmen.

**Dualpreise** sind ein Preis je Item. Sie sind **zulässig**, wenn keine wählbare Option billiger ist als die Preise ihrer
Items zusammen. Dann kostet jede Vervollständigung mindestens die Summe der Preise der offenen Items: das ist die Schranke.
Die **reduzierten Kosten** einer Option sind ihre Kosten minus die Preise ihrer Items. Bei zulässigen Preisen sind sie nie
negativ; sie sagen, um wie viel die Option teurer ist als das, was die Preise für ihre Items ansetzen. Die besten zulässigen
Preise liefert das **LP** (lineare Programm): jede Option darf mit einem Anteil zwischen 0 und 1 gewählt werden, jedes Item
muss zusammen auf genau 1 kommen. Sein Wert ist eine untere Schranke, und seine Schattenpreise sind optimale Dualpreise.
Ein Dualpreis darf negativ sein, weil jede Item-Bedingung eine Gleichung ist.

**Gezählt** werden **Knoten** (gesetzte Optionen, ohne den Start) und **LPs** (Aufrufe des LP-Lösers HiGHS). Die LP an der
Wurzel wird je Lauf nur einmal gelöst.
        """
    )
    st.markdown(
        """
| Verfahren in dieser Demo | Dualpreise bzw. Regel | Aufwand je Zustand |
|---|---|---|
| **ohne Kürzen** (nur Experiment 1) | keine Schranke, alle Auswahlen | nichts |
| **Teilkosten** | alle Preise 0: gekürzt wird nur, wenn die bisherigen Kosten schon zu hoch sind | nichts |
| **Anteilsschranke** | je offenem Item das kleinste „Kosten je Item“ unter seinen wählbaren Optionen | Listen ansehen |
| **Wurzel-Dualpreise** | die optimalen Preise der LP an der Wurzel, danach fest | eine LP einmal |
| **Maximum aus beiden** | die größere von Anteil und Wurzelpreisen | wie oben |
| **LP an jedem Zustand** | die optimalen Preise der LP am Zustand | eine LP |
| **LP faul** | zuerst das Maximum aus beiden; die LP nur, wenn das nicht kürzt | meist nichts, sonst eine LP |
| **Ganzzahl-Stopp** | ist die LP-Lösung am Zustand ganzzahlig, ist sie dort die beste Vervollständigung: Zweig erledigt | - |
| **Ryan-Foster** | andere Verzweigung: zwei Items **zusammen** in einer Option oder **getrennt** | eine LP |
| **gierige Startlösung** | immer die verträgliche Option mit den kleinsten Kosten je Item setzen | nichts |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.caption("Die Regler stehen bei der Instanz und bei den Experimenten.")

# --- Instanz und beste Auswahl -----------------------------------------------------------------------------------------

st.markdown("## 🎯 Instanz und billigste Auswahl")
st.caption("Diese Instanz gilt auch für die Experimente 2 bis 6 (Experiment 1 rechnet immer den Fünferring).")
c_family, c_size, c_seed, c_button = st.columns([2.4, 2, 1.3, 1.2])
with c_family:
    family = st.selectbox("Familie", list(C.FAMILY_LABELS), key="familie", format_func=C.FAMILY_LABELS.__getitem__)
n, gaps = current("n"), current("gaps")
with c_size:
    if family in C.TOUR_FAMILIES:
        seed_widget("n")
        n = st.slider("Kunden n", *bounds("n"), key="n",
                      help="Zahl der Kunden; die Optionen sind alle Touren bis zur Höchstgröße. Bei 15 Kunden rechnet die "
                           "Seite für eine neue Instanz je nach Zufalls-Seed einige Sekunden.")
        keep_widget("n")
    elif family == "luecke":
        seed_widget("gaps")
        gaps = st.select_slider("Optionen mit Lücke", C.GAP_CHOICES, key="gaps",
                                help="Zusätzliche Optionen aus zwei nicht benachbarten Items.")
        keep_widget("gaps")
seed = current("seed")
if family != "ring":
    with c_seed:
        seed_widget("seed")
        seed = st.number_input("Zufalls-Seed", *bounds("seed"), key="seed", step=1)
        keep_widget("seed")
    with c_button:
        st.button("🎲 Neuer Zufalls-Seed", key="seed_button", on_click=randomize_seed)
method = st.selectbox("Verfahren", list(C.METHODS), key="verfahren", format_func=lambda m: C.METHODS[m][0])

KEY = (family, int(n) if family in C.TOUR_FAMILIES else C.DEFAULT_N, int(seed) if family != "ring" else 0,
       int(gaps) if family == "luecke" else 0)
kp = instance(KEY)
with st.spinner("Suche läuft (bei 15 Kunden bis etwa 3 Sekunden) ..."):
    ref = lp_run(KEY, "lp_faul", True, None)  # Referenz für Optimum und billigste Auswahl
    run = method_run(KEY, method)
    base_root = root(KEY)

optimum = ref.wert if ref.bewiesen else math.inf
nodes = run.knoten
unit = "Verzweigungsknoten (samt Wurzel)" if method == "rf" else "Knoten"
m1, m2, m3, m4 = st.columns(4)
m1.metric("billigste Auswahl", E.fmt_val(optimum))
m2.metric("LP-Wert der Wurzel", E.fmt_val(base_root["value"]))
m3.metric("Verzweigungsknoten" if method == "rf" else "Knoten", E.fmt_int(nodes))
m4.metric("gelöste LPs", E.fmt_int(run.lps))
show(E.verdict_main(C.METHODS[method][0], optimum, base_root["value"], base_root["integral"], run.wert, nodes, run.lps,
                    run.abbruch, unit))
if ref.loesung is not None:
    best_weights = {o: 1.0 for o in ref.loesung}
    left, right = st.columns([3, 2])
    with left:
        st.plotly_chart(V.build_instance(kp, best_weights), width="stretch", key=f"main_picture_{KEY}", **PLOT)
        if kp.points is not None:
            st.caption("Quadrat: Depot, Punkte: Kunden (K1, K2 ...), Linien: die Touren der billigsten Auswahl in kürzester Reihenfolge.")
        elif family == "ring":
            st.caption("Die Items im Fünfeck: Linien sind gewählte Paare, Kreise gewählte Einzeloptionen.")
        else:
            st.caption("Je Zeile eine gewählte Option (Kosten in Klammern); Punkte bei ihren Items, Linien zwischen benachbarten Items.")
    with right:
        rows = V.selection_rows(kp, best_weights)
        st.dataframe([{k: r[k] for k in ("Option", "Items", "Kosten")} for r in rows], hide_index=True, width="stretch")
    if st.button("PDF mit der billigsten Auswahl erstellen", key="pdf_button"):
        summary = (f"Billigste Auswahl {E.fmt_val(optimum)}, LP-Wert der Wurzel {E.fmt_val(base_root['value'])}. "
                   f"{C.METHODS[method][0]}: {E.fmt_int(nodes)} {unit}, {E.fmt_int(run.lps)} LPs.")
        st.session_state["pdf"] = (KEY, method, build_pdf(
            "Set Partitioning: billigste Auswahl", instance_text(family, n, seed, gaps, kp), summary,
            [(r["Option"], r["Items"], r["Kosten"]) for r in V.selection_rows(kp, best_weights)]))
    stored = st.session_state.get("pdf")
    if stored and stored[0] == KEY and stored[1] == method:
        st.download_button("PDF herunterladen", stored[2], file_name="set-partitioning.pdf", mime="application/pdf",
                           key="pdf_download")
st.caption(f"Instanz: {instance_text(family, n, seed, gaps, kp)}. Optionen je Item nach Kosten je Item, keine Startlösung. "
           "Die billigste Auswahl oben rechnet „LP faul mit Ganzzahl-Stopp“. "
           "LP-Ecke, Dualpreise und alles, was daran hängt, können je nach Löserversion anders ausfallen.")

st.markdown("---")

# --- Experiment 1: Handbeispiel ----------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Der Fünferring von Hand")
ring = T.make_instance("ring")
st.markdown(
    "Fünf Items 1 bis 5. Die Optionen o1 bis o5 enthalten je ein Item (Kosten 6, 6, 6, 7, 6), o6 bis o10 die Paare "
    "{1,2}, {2,3}, {3,4}, {4,5} und {1,5} (Kosten 7, 8, 9, 8, 8). Die LP wählt jedes Paar **zur Hälfte** (Wert 20), die "
    "billigste exakte Überdeckung kostet **21**."
)
c1, c2 = st.columns([2, 2])
with c1:
    e1_bound = st.selectbox("Schranke", list(C.E1_BOUNDS), key="e1_bound", format_func=lambda b: C.E1_BOUNDS[b][0],
                            on_change=reset_step)
with c2:
    e1_order = st.radio("Reihenfolge der Optionen", ["kosten", "nummer"], key="e1_order", horizontal=True,
                        format_func=C.ORDER_LABELS.__getitem__, on_change=reset_step)
hand = hand_run(e1_bound, e1_order)
frames = len(hand.bilder)
if st.session_state["e1_step"] > frames:
    st.session_state["e1_step"] = frames
step = st.slider("Zustand", 1, max(frames, 2), key="e1_step", help="Zustände in der Reihenfolge, in der die Suche sie erreicht.")
frame = hand.bilder[min(step, frames) - 1]
by_number = {p.nummer: p for p in hand.bilder}
chosen = []
walker = frame
while walker.option is not None:
    chosen.append(walker.option)
    walker = by_number[walker.eltern]
chosen.reverse()
chosen_text = "{" + ", ".join(f"o{o + 1}" for o in chosen) + "}" if chosen else "nichts"
best_before = "noch keine" if frame.beste == math.inf else E.fmt_val(frame.beste)
detail = {"verzweigt": "wird verzweigt", "geschnitten": "wird gekürzt", "sackgasse": "ist eine Sackgasse",
          "loesung_neu": "ist eine neue beste Lösung", "loesung_nicht_besser": "ist eine Lösung, aber nicht billiger",
          "ganzzahlig": "ist durch eine ganzzahlige LP-Lösung erledigt", "lp_unzulaessig": "hat eine unzulässige LP"}[frame.status]
bound_text = ""
if frame.schranke is not None and frame.status in ("verzweigt", "geschnitten", "ganzzahlig"):
    bound_text = f" Kosten plus Schranke: {E.fmt_val(frame.schranke)}."
st.markdown(f"**Zustand {frame.nummer} von {frames}:** gesetzt {chosen_text}, Kosten {frame.kosten}, beste Lösung bisher "
            f"{best_before}.{bound_text} Der Zustand {detail}.")
col_tree, col_ring = st.columns([3, 2])
with col_tree:
    st.markdown("**Suchbaum** (blass: noch nicht erreicht; Rand: aktueller Zustand; Zahl: Kosten plus Schranke bzw. Kosten der Lösung)")
    st.plotly_chart(V.build_tree(V.algorithm_x_nodes(ring, hand.bilder), current=frame.nummer, height=430), width="stretch",
                    key=f"e1_tree_{e1_bound}_{e1_order}_{step}", **PLOT)
with col_ring:
    st.markdown("**Gesetzte Optionen**")
    st.plotly_chart(V.build_instance(ring, {o: 1.0 for o in chosen}, height=360), width="stretch",
                    key=f"e1_ring_{e1_bound}_{e1_order}_{step}", **PLOT)

ring_root = wurzel_lp(ring)
root_y = [ring_root.y[i] for i in range(ring.n)]
share_prices = anteil_preise(anteil_listen(ring.problem.options, ring.costs, ring.n),
                             anteil_je_option(ring.problem.options, ring.costs), build_masks(ring.problem).all_options,
                             range(ring.n))
use_share = e1_bound == "anteil"
prices = [share_prices[i] for i in range(ring.n)] if use_share else root_y
reduced = reduzierte_kosten(prices, ring.problem.options, ring.costs)
price_name = "Anteilsschranke" if use_share else "LP an der Wurzel"
with st.expander(f"Preise an der Wurzel ({price_name}) und reduzierte Kosten je Option", expanded=e1_bound in ("anteil", "wurzel")):
    st.dataframe([{"Item": i + 1, "Dualpreis y": E.fmt_val(prices[i])} for i in range(ring.n)], hide_index=True)
    st.dataframe([{"Option": f"o{o + 1}", "Items": ", ".join(str(i + 1) for i in ring.problem.options[o]),
                   "Kosten": ring.costs[o], "Preise zusammen": E.fmt_val(sum(prices[i] for i in ring.problem.options[o])),
                   "reduzierte Kosten": E.fmt_val(reduced[o])} for o in range(ring.m)], hide_index=True, width="stretch")
    st.markdown(f"Summe aller Preise (Schranke an der Wurzel): **{E.fmt_val(sum(prices))}**. Mit Wurzelpreisen gilt für jede "
                "Lösung: Kosten = LP-Wert + Summe der reduzierten Kosten ihrer Optionen.")
    solutions = solve(ring.problem, store_limit=None).found
    root_reduced = reduzierte_kosten(root_y, ring.problem.options, ring.costs)
    st.dataframe([{"exakte Überdeckung": "{" + ", ".join(f"o{o + 1}" for o in s) + "}", "Kosten": ring.cost(s),
                   "20 + reduzierte Kosten (Wurzel)": E.fmt_val(ring_root.wert + sum(root_reduced[o] for o in s))}
                  for s in sorted(solutions, key=lambda s: (ring.cost(s), s))], hide_index=True, width="stretch")
overview = []
nodes_by_bound = {}
for name, (label, *_rest) in C.E1_BOUNDS.items():
    both = {order: hand_run(name, order) for order in ("nummer", "kosten")}
    nodes_by_bound[name] = both[e1_order].knoten
    overview.append({"Schranke": label, **{f"{C.ORDER_LABELS[o]}: Knoten / LPs": f"{r.knoten} / {r.lps}" for o, r in both.items()}})
st.dataframe(overview, hide_index=True, width="stretch")
show(E.verdict_hand(ring_root.wert, hand.wert, nodes_by_bound, e1_bound, C.ORDER_LABELS[e1_order]))

st.markdown("---")

# --- Experiment 2: die Schrankenleiter ---------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2 (Kernfrage): Was ist eine gute Schranke wert?")
st.markdown(
    "Dieselbe Instanz, dieselbe Suche, nur die Schranke wechselt. Alle Stufen sind zulässige Dualpreise; die LP am Zustand "
    "liefert die höchste Schranke, die Anteilsschranke und die Wurzelpreise liegen nie darüber (Beweis im 📐-Expander)."
)
stages = T.ladder_stages(kp.n, family)
with st.spinner("Rechne die Stufen (bei 15 Kunden bis etwa 5 Sekunden) ..."):
    stage_results = {s: stage_run(KEY, s) for s in stages}
ladder_rows = {s: (r.knoten, r.lps, r.abbruch) for s, r in stage_results.items()}
st.plotly_chart(V.build_ladder_bars(ladder_rows, LADDER_LABELS), width="stretch", key=f"e2_ladder_{KEY}", **PLOT)
if family == "touren":
    st.caption(f"Ganz ohne Kürzen hätte dieser Baum {E.fmt_int(knoten_ohne_kuerzen(kp.n))} Knoten (Formel, nicht durchsucht; "
               "er hängt nur an den Optionen, nicht an den Kosten)."
               + ("" if "teilkosten" in stages else f" Teilkosten rechnet die App nur bis {C.PARTIAL_COST_MAX_N} Kunden live."))
show(E.verdict_ladder(ladder_rows))

data = tables()
view_n = kp.n if family == "touren" and kp.n in (9, 12, 15) else 15
st.markdown(f"**Vorgerechnet: 10 Touren-Instanzen mit {view_n} Kunden** (Zufalls-Seeds 1 bis 10, Optionen nach Kosten je "
            "Item, keine Startlösung)")
e2_view = st.selectbox("Verteilung über die 10 Zufalls-Seeds für die Stufe", list(VIEW_LABELS), key="e2_view",
                       format_func=VIEW_LABELS.__getitem__)
values = data["ladder"][str(view_n)][e2_view]["nodes"]
st.plotly_chart(V.build_seed_bars(values, C.LADDER_SEEDS, E.med(values), VIEW_LABELS[e2_view]), width="stretch",
                key=f"e2_seeds_{view_n}_{e2_view}", **PLOT)


def median_cell(row, key_name):
    if key_name not in row:
        return "nicht gerechnet"
    block = row[key_name]
    text = E.fmt_med(E.med(block["nodes"]))
    if any(block["lps"]):
        text += f" ({E.fmt_med(E.med(block['lps']))})"
    if E.aborted_count(block):
        text += f", {E.aborted_count(block)} abgebrochen"
    return text


columns = [("teilkosten", "Teilkosten"), ("anteil", "Anteil"), ("wurzel", "Wurzelpreise"), ("beide", "Maximum"),
           ("lp", "LP je Zustand"), ("lp_faul", "LP faul"), ("lp_faul_stopp", "faul + Stopp")]
st.dataframe([{"Kunden": int(k), **{label: median_cell(row, name) for name, label in columns}}
              for k, row in sorted(data["ladder"].items(), key=lambda kv: int(kv[0]))], hide_index=True, width="stretch")
st.caption(f"Median der Knoten, in Klammern Median der LPs; Abbruch nach {E.fmt_int(C.LADDER_NODE_LIMIT)} Knoten (der Wert "
           "zählt dann als Untergrenze mit). Die Werte schwanken stark von Instanz zu Instanz.")

st.markdown("---")

# --- Experiment 3: erst billig, dann teuer -----------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Erst billig, dann teuer")
st.markdown(
    "In dieser Umsetzung (SciPy, ohne Warmstart) dürfte eine LP viel mehr kosten als ein Blick in die Listen (nicht "
    "gemessen). Die **faule** Fassung fragt zuerst die billige Schranke und löst die "
    "LP nur, wenn die nicht kürzt. Weil die billige Schranke nie größer als der LP-Wert ist, kürzt sie nie, wo die LP nicht "
    "gekürzt hätte: derselbe Baum (mit Ganzzahl-Stopp, weil beide an jedem Zustand dieselbe LP mit denselben Spalten lösen). "
    "Zum Vergleich: die LP nur an den oberen Zuständen, darunter die Anteilsschranke."
)
c1, c2 = st.columns([3, 2])
with c1:
    e3_strategy = st.selectbox("LP-Strategie", list(C.E3_STRATEGIES), key="e3_strategy",
                               format_func=C.E3_STRATEGIES.__getitem__)
with c2:
    e3_stop = st.toggle("Ganzzahl-Stopp", key="e3_stop", help="Zustände mit ganzzahliger LP-Lösung sind erledigt.")
with st.spinner("Rechne die LP an jedem Zustand und die gewählte Strategie (bei 15 Kunden bis etwa 4 Sekunden) ..."):
    full = lp_run(KEY, "lp", e3_stop, None)
    picked = strategy_run(KEY, e3_strategy, e3_stop)
    lazy = strategy_run(KEY, "faul", e3_stop)
    share = search_run(KEY, "anteil", "kosten", math.inf)
same_tree = [(p.eltern, p.option) for p in full.bilder] == [(p.eltern, p.option) for p in lazy.bilder]
aborted3 = full.abbruch or picked.abbruch or lazy.abbruch
live = [("LP je Zustand", full.knoten, full.lps), ("faul", lazy.knoten, lazy.lps),
        ("nur Anteil", share.knoten, share.lps)]
if e3_strategy != "faul":
    live.append((f"Tiefe unter {e3_strategy[1:]}", picked.knoten, picked.lps))
frozen_points = None
if family == "touren" and kp.n == 15:
    block = data["ladder"]["15"]
    if e3_stop:
        names = [("LP je Zustand", block["lp_stopp"]), ("faul", block["lp_faul_stopp"])]
    else:
        names = ([("LP je Zustand", block["lp"]), ("faul", block["lp_faul"]), ("nur Anteil", block["anteil"])]
                 + [(f"Tiefe unter {d}", data["depth"][f"d{d}"]) for d in (1, 2, 3, 4, 5)])
    frozen_points = [(label, E.med(b["nodes"]), E.med(b["lps"])) for label, b in names]
m1, m2, m3 = st.columns(3)
m1.metric("Knoten (gewählt)", E.fmt_int(picked.knoten))
m2.metric("LPs (gewählt)", E.fmt_int(picked.lps))
m3.metric("LPs an jedem Zustand", E.fmt_int(full.lps))
st.plotly_chart(V.build_scatter(live, frozen_points), width="stretch", key=f"e3_scatter_{KEY}_{e3_strategy}_{e3_stop}", **PLOT)
if frozen_points is None:
    st.caption("Vorgerechnete Mediane gibt es für Touren bis 3 Kunden mit 15 Kunden; für diese Instanz sind nur die eigenen Punkte gezeigt.")
show(E.verdict_lazy(e3_strategy, e3_stop, (full.knoten, full.lps), (picked.knoten, picked.lps), same_tree, aborted3))
low, high = E.lazy_savings(data)
depth_rows = [("nur Anteilsschranke", data["ladder"]["15"]["anteil"])] + [
    (f"LP an Zuständen mit Tiefe unter {d}", data["depth"][f"d{d}"]) for d in (1, 2, 3, 4, 5)] + [
    ("LP an jedem Zustand", data["ladder"]["15"]["lp"]), ("LP faul", data["ladder"]["15"]["lp_faul"])]
st.dataframe([{"Strategie (15 Kunden, Seeds 1 bis 10)": label, "Knoten (Median)": E.fmt_med(E.med(b["nodes"])),
               "LPs (Median)": E.fmt_med(E.med(b["lps"]))} for label, b in depth_rows], hide_index=True, width="stretch")
st.caption(f"Vorgerechnet ohne Ganzzahl-Stopp. Auf den 40 Instanzen mit 9 bis 18 Kunden sparte die faule Fassung je Instanz "
           f"{E.fmt_pct(low)} bis {E.fmt_pct(high)} der LPs bei gleichem Baum.")

st.markdown("---")

# --- Experiment 4: die erste Lösung ------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Was eine gute erste Lösung wert ist")
st.markdown(
    "Anhand der Kosten gekürzt wird erst, wenn es eine Lösung zum Vergleichen gibt. Man kann mit der **gierigen Lösung** starten, oder, nur als "
    "Gedankenexperiment, das **Optimum** schon kennen: Dann bleibt der reine Beweis, dass es nichts Billigeres gibt."
)
c1, c2, c3 = st.columns([2, 2, 2])
with c1:
    e4_bound = st.radio("Schranke", list(C.E4_BOUNDS), key="e4_bound", format_func=lambda b: C.E4_BOUNDS[b][0])
with c2:
    e4_order = st.selectbox("Reihenfolge der Optionen", list(C.ORDER_LABELS), key="e4_order",
                            format_func=C.ORDER_LABELS.__getitem__)
with c3:
    e4_start = st.radio("Start", list(C.E4_STARTS), key="e4_start", format_func=C.E4_STARTS.__getitem__)
greedy_value = gieriger_start(kp)[0]
with st.spinner("Suche mit den drei Starts (bei 15 Kunden bis etwa 4 Sekunden) ..."):
    start_results = {name: search_run(KEY, C.E4_BOUNDS[e4_bound][1], e4_order, T.start_value(kp, name, optimum))
                     for name in C.E4_STARTS}
picked4 = start_results[e4_start]
when = picked4.knoten_bei_bestwert
if when is not None:
    when_text = E.fmt_int(when)
elif e4_start == "keine":
    when_text = "–"
else:
    when_text = "von Anfang an bekannt"
m1, m2, m3 = st.columns(3)
m1.metric("gierige Lösung", E.fmt_val(greedy_value))
m2.metric("Knoten (gewählter Start)", E.fmt_int(picked4.knoten))
m3.metric("Optimum gefunden nach Knoten", when_text, help="„von Anfang an bekannt“: keine billigere Lösung als die Startlösung gefunden.")
st.dataframe([{"Start": C.E4_STARTS[name], "Wert zu Beginn": E.fmt_val(T.start_value(kp, name, optimum)),
               "Knoten": E.fmt_int(r.knoten), "LPs": E.fmt_int(r.lps),
               "bessere Lösung gefunden nach Knoten": "keine" if r.knoten_bei_bestwert is None else E.fmt_int(r.knoten_bei_bestwert),
               "abgebrochen": "ja" if r.abbruch else "nein"} for name, r in start_results.items()], hide_index=True, width="stretch")
show(E.verdict_start(optimum, greedy_value, start_results["keine"].knoten, start_results["gierig"].knoten,
                     start_results["optimum"].knoten, C.E4_BOUNDS[e4_bound][0],
                     any(r.abbruch for r in start_results.values()) or optimum == math.inf))
with st.expander("Vorgerechnet: Startlösung und Reihenfolge auf 10 Touren-Instanzen mit 15 Kunden"):
    excess = data["start"]["greedy_excess"]
    st.markdown(f"Die gierige Lösung lag im Median {E.fmt_pct(E.med(excess))} über dem Optimum ({E.fmt_pct(min(excess))} bis "
                f"{E.fmt_pct(max(excess))}); optimal war sie in {data['start']['greedy_optimal']} von 10 Instanzen.")
    labels = {"anteil": "Anteil", "wurzel": "Wurzelpreise", "lp": "LP an jedem Zustand", "lp_stopp": "LP mit Ganzzahl-Stopp",
              "lp_faul_stopp": "LP faul mit Ganzzahl-Stopp"}
    st.dataframe([{"Schranke": labels[name], **{f"{C.E4_STARTS[s]}: Knoten (Median)": E.fmt_med(E.med(block[s]["nodes"]))
                                                for s in C.E4_STARTS}}
                  for name, block in data["start"].items() if isinstance(block, dict)], hide_index=True, width="stretch")
    st.markdown("**Reihenfolge der Optionen** (ohne Startlösung, Median der Knoten):")
    st.dataframe([{"Schranke": labels[name], **{C.ORDER_LABELS[o]: E.fmt_med(E.med(block[o]["nodes"])) for o in C.ORDER_LABELS}}
                  for name, block in data["order"].items()], hide_index=True, width="stretch")
    st.caption("Die Nummernfolge setzt hier die Einzeltouren zuerst, weil die Optionen nach Tourgröße nummeriert sind. "
               "„Reduzierte Kosten“ löst dafür die LP an der Wurzel (eine LP).")

st.markdown("---")

# --- Experiment 5: Ganzzahligkeit ---------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Wann ist die LP an der Wurzel ganzzahlig?")
integrality = data["integrality"]
st.markdown(
    "**Naheliegender Fehlschluss:** „Bei Set Partitioning ist die LP-Relaxation fast immer ganzzahlig.“ In dieser Messreihe "
    f"war die Ecke bei Touren bis 3 Kunden mit 15 Kunden in {integrality['touren15']['integral']} von 100 Instanzen "
    f"ganzzahlig, bei den Zufallskosten in {integrality['zufall24']['integral']} von 100. 100 von 100 gibt es bei den "
    "**Intervallen**: Dort ist das ein Satz (die Matrix ist total unimodular), kein Zufall. Umgekehrt hebt **eine** Option mit "
    f"Lücke die Garantie auf, brach die Ganzzahligkeit aber nur in {100 - integrality['luecke1']['integral']} von 100 Instanzen."
)
col_a, col_b = st.columns([3, 2])
with col_a:
    st.markdown("**LP-Lösung dieser Instanz** (durchgezogen bzw. Quadrat: Wert 1; gestrichelt bzw. Raute: gebrochen)")
    st.plotly_chart(V.build_instance(kp, base_root["x"]), width="stretch", key=f"e5_lp_{KEY}", **PLOT)
with col_b:
    st.dataframe(V.selection_rows(kp, base_root["x"]), hide_index=True, width="stretch")
name = table_family(family, kp.n, int(gaps))
frozen_count = None if name is None else integrality[name]["integral"]
show(E.verdict_integral(base_root["integral"], base_root["value"], optimum, len(base_root["fractional"]), frozen_count,
                        None if name is None else integrality[name]["runs"], family == "intervalle"))
col_a, col_b = st.columns([3, 2])
with col_a:
    order_names = ["touren9", "touren12", "touren15", "touren18", "zweier15", "zufall24", "intervalle24", "umnummeriert24",
                   "luecke1", "luecke32"]
    st.plotly_chart(V.build_integral_bars([(INTEGRAL_NAMES[k], integrality[k]["integral"], integrality[k]["runs"])
                                           for k in order_names], INTEGRAL_NAMES.get(name)),
                    width="stretch", key=f"e5_bars_{name}", **PLOT)
with col_b:
    gap_values = [0] + list(C.GAP_CHOICES)
    gap_counts = [integrality["intervalle24"]["integral"]] + [integrality[f"luecke{k}"]["integral"] for k in C.GAP_CHOICES]
    st.plotly_chart(V.build_gap_line(gap_values, gap_counts, int(gaps) if family == "luecke" else None), width="stretch",
                    key=f"e5_gaps_{family}_{gaps}", **PLOT)
t15 = integrality["touren15"]
st.caption(f"Vorgerechnet über 100 Instanzen je Familie (Zufalls-Seeds 1 bis 100), Ecke vom dualen Simplex. Bei den "
           f"{t15['fractional']} gebrochenen Instanzen mit 15 Kunden war die Lücke im Median {E.fmt_pct(t15['gap_median'], 2)} "
           f"(höchstens {E.fmt_pct(t15['gap_max'], 2)}); nur in {t15['ceil_hits']} erreichte die aufgerundete LP-Schranke "
           f"das Optimum. Welche Ecke gefunden wird, kann vom Löser abhängen: Bei den Zweiertouren urteilt das "
           f"Innere-Punkte-Verfahren in {integrality['zweier15']['ipm_different']} von 100 Instanzen anders.")
st.caption("Von Hand nachzurechnen: drei Items, drei Paare zu je 4 (ein Dreieck). Jedes Paar zur Hälfte ist LP-zulässig und "
           "kostet 6, eine exakte Überdeckung gibt es nicht. Um das verstümmelte Brett geht es in der Demo "
           f"[verstuemmeltes-brett]({REPO}verstuemmeltes-brett-demo).")

st.markdown("---")

# --- Experiment 6: Ryan-Foster ------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Ryan-Foster als Gegenregel")
st.markdown(
    "Statt ein Item zu wählen und seine Optionen durchzuprobieren, wählt **Ryan-Foster** zwei Items, die in der LP-Lösung "
    "nur **teilweise** in derselben Option liegen: Im einen Zweig müssen sie **zusammen** liegen (Optionen mit genau einem der "
    "beiden fallen weg), im anderen **getrennt**. Beide Verfahren rechnen hier mit LP und Ganzzahl-Stopp, dazu ist die faule "
    "Item-Verzweigung angegeben. Verglichen wird die Zahl der LPs, nicht die Zeit."
)
with st.spinner("Rechne beide Verzweigungsregeln (bei 15 Kunden bis etwa 3 Sekunden) ..."):
    item_full = lp_run(KEY, "lp", True, None)
    item_lazy = lp_run(KEY, "lp_faul", True, None)
    rf = rf_run(KEY)
m1, m2, m3 = st.columns(3)
m1.metric("LPs, Item-Verzweigung an jedem Zustand", E.fmt_int(item_full.lps))
m2.metric("LPs, Item-Verzweigung faul", E.fmt_int(item_lazy.lps))
m3.metric("LPs, Ryan-Foster", E.fmt_int(rf.lps))
item_states = len(item_full.bilder)
if item_states <= C.MAX_TREE_STATES and len(rf.bilder) <= C.MAX_TREE_STATES:
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"**Item-Verzweigung** ({E.nodes_word(item_full.knoten)})")
        st.plotly_chart(V.build_tree(V.algorithm_x_nodes(kp, item_full.bilder)), width="stretch", key=f"e6_item_{KEY}", **PLOT)
    with col_b:
        st.markdown(f"**Ryan-Foster** ({E.fmt_int(rf.knoten)} Verzweigungsknoten samt Wurzel)")
        st.plotly_chart(V.build_tree(V.rf_nodes(kp, rf.bilder)), width="stretch", key=f"e6_rf_{KEY}", **PLOT)
    st.caption("Zahl am Zustand: Kosten plus LP-Wert (Item-Verzweigung) bzw. LP-Wert (Ryan-Foster). Fahren Sie über einen Punkt.")
else:
    rf_depth = {p.nummer: p.tiefe for p in rf.bilder}
    st.markdown(f"Die Bäume sind zu groß für ein Bild ({E.fmt_int(item_states)} und {E.fmt_int(len(rf.bilder))} Zustände): "
                "Zustände je Tiefe.")
    st.plotly_chart(V.build_depth_profile(T.depth_counts(item_full.bilder, lambda p: p.tiefe), "Item-Verzweigung",
                                          T.depth_counts(rf.bilder, lambda p: rf_depth[p.nummer]), "Ryan-Foster"),
                    width="stretch", key=f"e6_depth_{KEY}", **PLOT)
rf_table = data["ryan_foster"]
rf_name = {"touren": f"touren{kp.n}", "zufall": "zufall24", "intervalle": "intervalle24"}.get(family)
frozen_rf = None
if rf_name in rf_table:
    block = rf_table[rf_name]
    frozen_rf = (RF_NAMES[rf_name], *E.rf_counts(block))
show(E.verdict_rf(rf.lps, item_full.lps, item_lazy.lps, item_full.abbruch or item_lazy.abbruch or rf.abbruch, frozen_rf))


def lp_cell(block):
    return f"{E.fmt_med(E.med(block['lps']))} / {E.fmt_int(max(block['lps']))}"


rf_rows = []
for k, b in rf_table.items():
    fewer_lazy, more_lazy, fewer_full, runs = E.rf_counts(b)
    rf_rows.append({"Familie (je 10 Instanzen)": RF_NAMES[k], "Item, LP je Zustand: LPs Median / Max": lp_cell(b["item_lp_stopp"]),
                    "Item faul: LPs Median / Max": lp_cell(b["item_faul_stopp"]), "Ryan-Foster: LPs Median / Max": lp_cell(b["rf"]),
                    "RF gegen faul: weniger / gleich / mehr": f"{fewer_lazy} / {runs - fewer_lazy - more_lazy} / {more_lazy}",
                    "RF weniger als je Zustand": f"{fewer_full} von {runs}"})
st.dataframe(rf_rows, hide_index=True, width="stretch")
st.caption("Vorgerechnet, Zufalls-Seeds 1 bis 10, alle mit Ganzzahl-Stopp. Gewählt wird bei Ryan-Foster das Paar mit dem Wert "
           "am nächsten an 1/2, bei Gleichstand das kleinste Paar; die Zahlen hängen an dieser Regel und an der gefundenen "
           "LP-Ecke. Die LPs beider Regeln sind verschieden groß.")

st.markdown("---")

# --- Wo die Annahmen enden ----------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
limit = data["limit"]
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| Alle Optionen liegen **vor** | Bei vielen Items sind es zu viele; man erzeugt sie erst nach Bedarf aus den Dualpreisen (Spaltengenerierung), hier nicht | [pricing-dualpreise]({REPO}pricing-dualpreise-demo), [branch-and-price]({REPO}branch-and-price-demo) |
| Jedes Item **genau** einmal | Wenn Teiltouren zulässig und nie teurer sind, löst die Überdeckungsfassung (mindestens einmal) dasselbe Problem; bei den Touren hier ist das so | [crew-pairing]({REPO}crew-pairing-demo) rechnet mit Überdeckung |
| Reduzierte Kosten nur als Schranke | Man kann damit auch Optionen vorab streichen; hier nicht umgesetzt | [kantenstreichung-pricing]({REPO}kantenstreichung-pricing-demo) (Kanten) |
| Instanzen klein | Mit {C.LIMIT_N} Kunden ({E.fmt_int(limit['options'])} Optionen, vorgerechnet) brach die Suche mit Wurzelpreisen und der Reihenfolge nach reduzierten Kosten in {E.aborted_count(limit['wurzel_reduziert'])} von 10 Instanzen nach 1 000 000 Knoten ab (mit „Kosten je Item“ in keiner; einzeln nachgerechnet) | - |
| Ausgedachte Touren | Keine Zeitfenster, Kapazitäten oder Festkosten; nichts davon ist gemessen | - |
| Python mit SciPy, jede LP neu | Kein Warmstart: Zeiten sagen nichts über Optimierungslöser, deshalb zählt die Demo nur Knoten und LPs | - |
"""
)
st.markdown(
    f"Wie die Wahl des **Items** allein die Suche prägt (ohne Kosten), zeigt [Welches Item zuerst?]({REPO}item-wahl-demo); "
    f"die Grundlage ist [Algorithmus X und Dancing Links]({REPO}algorithmus-x-demo). Eine Heuristik, die nur gute zulässige "
    f"Lösungen sucht, vergleicht die Demo [primalheuristiken]({REPO}primalheuristiken-demo) unter anderem an "
    f"Partitionierungs-Instanzen. Wie man die Größe eines Suchbaums schätzt, ohne ihn zu durchsuchen: "
    f"[Knuth-Schätzer]({REPO}knuth-schaetzer-demo)."
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown("**Gegeben** Items $1,\\dots,n$ und Optionen $o$ (nicht leere Item-Mengen) mit ganzzahligen Kosten $c_o \\ge 0$; "
                "**gesucht** eine Auswahl mit kleinsten Kosten, die jedes Item genau einmal enthält.")
    st.markdown(r"""$$
\min \sum_o c_o x_o \quad\text{unter}\quad \sum_{o \ni i} x_o = 1 \;\; (i = 1,\dots,n), \quad x_o \in \{0,1\}
$$""")
    st.markdown("Die **LP-Relaxation** ersetzt $x_o \\in \\{0,1\\}$ durch $x_o \\ge 0$. Ihr **duales** Programm ist:")
    st.markdown(r"""$$
\max \sum_i y_i \quad\text{unter}\quad \sum_{i \in o} y_i \le c_o \;\; \text{für alle } o \qquad (y_i \text{ ohne Vorzeichenbedingung})
$$""")
    st.markdown(
        "**Schwache Dualität:** Sind die $y$ zulässig für die noch wählbaren Optionen, so kostet jede Vervollständigung $S$ "
        "eines Zustands mit offenen Items $O$ mindestens:"
    )
    st.markdown(r"""$$
\sum_{o \in S} c_o \;\ge\; \sum_{o \in S} \sum_{i \in o} y_i \;=\; \sum_{i \in O} y_i
$$""")
    st.markdown(
        "**Anteilsschranke ist zulässig:** Mit $y_i = \\min_{o \\ni i} c_o/|o|$ (nur wählbare Optionen) gilt für jede "
        "wählbare Option $o$:"
    )
    st.markdown(r"""$$
\sum_{i \in o} y_i \;\le\; \sum_{i \in o} \frac{c_o}{|o|} \;=\; c_o
$$""")
    st.markdown(
        "Die **Wurzelpreise** bleiben an jedem Zustand zulässig, weil dort nur Optionen wegfallen. Beide Schranken sind deshalb "
        "höchstens so groß wie der LP-Wert am Zustand; die faule Fassung kürzt nur, wo auch die LP gekürzt hätte, und fragt "
        "sonst die LP: **gleicher Baum**. Ohne Ganzzahl-Stopp hängt das nur am LP-Wert, der eindeutig ist. Mit Ganzzahl-Stopp "
        "hängt es auch an der gefundenen Ecke; deshalb bekommt jede LP die Spalten in derselben Reihenfolge, so dass beide "
        "Fassungen an einem Zustand dieselbe Lösung erhalten."
    )
    st.markdown("**Reduzierte Kosten.** Mit den Wurzelpreisen $y$ und dem LP-Wert $z = \\sum_i y_i$ gilt für die gesetzte "
                "Teilauswahl $S$ und die offenen Items $O$:")
    st.markdown(r"""$$
\sum_{o \in S} c_o + \sum_{i \in O} y_i \;=\; z + \sum_{o \in S} \Big( c_o - \sum_{i \in o} y_i \Big)
$$""")
    st.markdown("**Kürzen.** Weil alle Kosten ganzzahlig sind, wird mit der unteren Schranke $L$ gekürzt, wenn")
    st.markdown(r"""$$
\Big\lceil \sum_{o \in S} c_o + L - 10^{-6} \Big\rceil \;\ge\; \text{beste bekannte Lösung}
$$""")
    st.markdown(
        "**Ryan-Foster.** Ist eine Basislösung der LP gebrochen, gibt es zwei Items $r, s$, deren gemeinsam deckende Optionen "
        "zusammen echt zwischen 0 und 1 liegen (Barnhart u. a.). Ein Zweig erzwingt „zusammen“, der andere „getrennt“.\n\n"
        "**Ganzzahligkeit.** Stehen die Items jeder Option in einer gemeinsamen Reihenfolge nebeneinander, ist die Matrix "
        "(Intervallmatrix) **total unimodular**; bei ganzzahliger rechter Seite sind dann alle Ecken ganzzahlig. Quelle: "
        "Eklavya Sharma, Notizen „Integer Programming: Total Unimodularity“, Lemma 7 und Theorem 2; die Anwendung auf "
        "Optionen ist eine Folgerung. Umnummerieren der Items ändert daran nichts.\n\n"
        "**Literatur.** Barnhart, Johnson, Nemhauser, Savelsbergh, Vance: Branch-and-Price (Operations Research 46, 1998; "
        "gelesen in der Autorenfassung): Crew- und Tourenplanung als Set Partitioning, Ryan-Foster-Verzweigung, Überdeckungs- "
        "statt Partitionierungsfassung. Knuth, TAOCP, Vorabheft zu Dancing Links (2019; nicht am Druck geprüft): Items und "
        "Optionen, Algorithmus X mit Kosten."
    )

st.markdown("---")
sync_query_params()
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html)."
)
