"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

from __future__ import annotations

import math
from typing import NamedTuple

import plotly.graph_objects as go

import gwu_constants as C
from gwu_evaluation import fmt_dec, fmt_int, fmt_val
from gwu_instanzen import DEPOT, Kostenproblem, kuerzeste_rundreise

PLAIN = "rgba(0,0,0,0)"


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), showlegend=legend,
                      legend=dict(orientation="h", y=-0.15), plot_bgcolor=PLAIN)
    return lock_axes(fig)


# ------------------------------------------------------------------------------------------------------------ Beschriftungen

def item_label(kp: Kostenproblem, item: int) -> str:
    return kp.problem.items[item]


def option_label(kp: Kostenproblem, option: int) -> str:
    return f"o{option + 1} {{{', '.join(item_label(kp, i) for i in kp.problem.options[option])}}}"


def selection_rows(kp: Kostenproblem, weights: dict[int, float]) -> list[dict]:
    """Zeilen für Tabellen: die Optionen mit Gewicht, nach Optionsnummer."""
    return [{"Option": f"o{o + 1}", "Items": ", ".join(item_label(kp, i) for i in kp.problem.options[o]), "Kosten": kp.costs[o],
             "Wert x": fmt_val(weights[o])} for o in sorted(weights)]


def _is_full(value: float) -> bool:
    return value > 1 - 1e-6


# ------------------------------------------------------------------------------------------------------------ Instanzbilder

def ring_points(n: int) -> list[tuple[float, float]]:
    """Items des Handbeispiels auf einem regelmäßigen Fünfeck."""
    return [(50 + 40 * math.sin(2 * math.pi * k / n), 50 + 40 * math.cos(2 * math.pi * k / n)) for k in range(n)]


def tour_path(kp: Kostenproblem, option: int) -> list[tuple[float, float]]:
    """Linienzug einer Tour: Depot, Kunden in der kürzesten Reihenfolge, Depot."""
    _, order = kuerzeste_rundreise(kp.points, kp.problem.options[option])
    return [DEPOT] + [kp.points[i] for i in order] + [DEPOT]


def _geometry(kp: Kostenproblem, weights: dict[int, float], height: int):
    ring = kp.points is None
    points = ring_points(kp.n) if ring else list(kp.points)
    fig = go.Figure()
    for o in sorted(weights):
        full = _is_full(weights[o])
        color = C.COLOR_CHOSEN if full else C.COLOR_FRACTION
        hover = f"{option_label(kp, o)}: Kosten {kp.costs[o]}, Wert {fmt_val(weights[o])}"
        if ring:
            items = kp.problem.options[o]
            if len(items) == 1:
                x, y = points[items[0]]
                fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", marker=dict(size=44, color=PLAIN, line=dict(color=color, width=4)),
                                         hovertemplate=hover + "<extra></extra>", showlegend=False))
                continue
            path = [points[i] for i in items]
        else:
            path = tour_path(kp, o)
        xs, ys = [p[0] for p in path], [p[1] for p in path]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=color, width=3, dash="solid" if full else "dash"),
                                 hoveron="points", hovertemplate=hover + "<extra></extra>", showlegend=False))
        if not full:
            inner = path[1:-1] if not ring else path
            cx, cy = sum(p[0] for p in inner) / len(inner), sum(p[1] for p in inner) / len(inner)
            fig.add_annotation(x=cx, y=cy, text=fmt_val(weights[o]), showarrow=False, bgcolor="rgba(255,255,255,0.88)",
                               font=dict(color="#7a4a12", size=11))
    fig.add_trace(go.Scatter(x=[p[0] for p in points], y=[p[1] for p in points], mode="markers+text",
                             text=[item_label(kp, i) for i in range(kp.n)], textposition="top center",
                             marker=dict(size=11, color=C.COLOR_LINE), hovertemplate="%{text}<extra></extra>", showlegend=False))
    if not ring:
        fig.add_trace(go.Scatter(x=[DEPOT[0]], y=[DEPOT[1]], mode="markers", marker=dict(size=13, color=C.COLOR_DEPOT, symbol="square"),
                                 hovertemplate="Depot<extra></extra>", showlegend=False))
    # unsichtbare Eckmarker geben Rand, ohne die Achsen fest vorzugeben (sonst verzerrt scaleanchor das Bild)
    fig.add_trace(go.Scatter(x=[-4, 104], y=[-4, 108], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    return _base(fig, height, legend=False)


def segments(items) -> list[tuple[int, int]]:
    """Zusammenhängende Abschnitte einer sortierten Itemfolge als (erstes, letztes)."""
    out = []
    for i in sorted(items):
        if out and i == out[-1][1] + 1:
            out[-1] = (out[-1][0], i)
        else:
            out.append((i, i))
    return out


def _option_rows(kp: Kostenproblem, weights: dict[int, float]):
    """Matrixansicht: je Option eine Zeile mit Punkten bei ihren Items; Linien nur zwischen benachbarten Items."""
    fig = go.Figure()
    order = sorted(weights, key=lambda o: (kp.problem.options[o], o))
    for row, o in enumerate(order):
        full = _is_full(weights[o])
        color = C.COLOR_CHOSEN if full else C.COLOR_FRACTION
        hover = f"{option_label(kp, o)}: Kosten {kp.costs[o]}, Wert {fmt_val(weights[o])}<extra></extra>"
        items = kp.problem.options[o]
        for first, last in segments(items):
            if last > first:
                fig.add_trace(go.Scatter(x=[first + 1, last + 1], y=[row, row], mode="lines", line=dict(color=color, width=5),
                                         hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=[i + 1 for i in items], y=[row] * len(items), mode="markers",
                                 marker=dict(size=10, color=color, symbol="square" if full else "diamond"),
                                 hovertemplate=hover, showlegend=False))
    labels = [f"o{o + 1} ({kp.costs[o]}{'' if _is_full(weights[o]) else ', x = ' + fmt_val(weights[o])})" for o in order]
    fig.update_yaxes(tickmode="array", tickvals=list(range(len(order))), ticktext=labels, autorange="reversed")
    fig.update_xaxes(title_text="Item", dtick=1, range=[0.4, kp.n + 0.6], showgrid=True, gridcolor="rgba(128,128,128,0.18)")
    return _base(fig, height=max(240, 60 + 22 * len(order)), legend=False)


def build_instance(kp: Kostenproblem, weights: dict[int, float], height: int = 430):
    """Touren und Fünferring als Bild, andere Familien als Matrixzeilen. weights: Option -> x (1 = ganz gewählt)."""
    if kp.points is not None or kp.family == "ring":
        return _geometry(kp, weights, height)
    return _option_rows(kp, weights)


# ---------------------------------------------------------------------------------------------------------------- Suchbäume

class TreeNode(NamedTuple):
    number: int
    parent: int | None
    status: str
    label: str          # kurz, neben dem Knoten (kleine Bäume)
    edge: str           # an der Kante vom Elternknoten
    hover: str


def algorithm_x_nodes(kp: Kostenproblem, pictures) -> list[TreeNode]:
    nodes = []
    for p in pictures:
        bound = "" if p.schranke is None else ("∞" if p.schranke == math.inf else fmt_val(p.schranke))
        hover = (f"Zustand {p.nummer}, Tiefe {p.tiefe}, Kosten {p.kosten}"
                 + (f", Kosten + Schranke {bound}" if bound else "")
                 + (f", gewähltes Item {item_label(kp, p.item)}" if p.item is not None else "")
                 + f": {C.STATUS_LABELS[p.status]}")
        edge = "" if p.option is None else f"o{p.option + 1}"
        label = fmt_val(p.kosten) if p.status in ("loesung_neu", "loesung_nicht_besser") else bound
        nodes.append(TreeNode(p.nummer, p.eltern, p.status, label, edge, hover))
    return nodes


def rf_nodes(kp: Kostenproblem, pictures) -> list[TreeNode]:
    nodes = []
    for p in pictures:
        value = "" if p.wert is None else ("∞" if p.wert == math.inf else fmt_val(p.wert))
        edge = ""
        if p.kante is not None:
            r, s = p.paar_eltern
            edge = f"{item_label(kp, r)}+{item_label(kp, s)} {p.kante}"
        hover = (f"Knoten {p.nummer}, Tiefe {p.tiefe}, {p.spalten} Optionen"
                 + (f", LP {value}" if value else "") + (f", {edge}" if edge else "") + f": {C.STATUS_LABELS[p.status]}")
        nodes.append(TreeNode(p.nummer, p.eltern, p.status, value, edge, hover))
    return nodes


def tree_positions(nodes) -> dict[int, tuple[float, int]]:
    """Lage je Knoten: Blätter in Besuchsfolge nebeneinander, Eltern mittig über ihren Kindern; y = Tiefe."""
    children: dict[int, list[int]] = {}
    depth: dict[int, int] = {}
    for node in nodes:
        depth[node.number] = 0 if node.parent is None else depth[node.parent] + 1
        if node.parent is not None:
            children.setdefault(node.parent, []).append(node.number)
    x: dict[int, float] = {}
    leaf = 0
    for node in nodes:
        if node.number not in children:
            x[node.number] = float(leaf)
            leaf += 1
    for node in reversed(nodes):
        if node.number in children:
            kids = [x[c] for c in children[node.number] if c in x]
            x[node.number] = sum(kids) / len(kids)
    return {n.number: (x[n.number], depth[n.number]) for n in nodes}


def build_tree(nodes, current: int | None = None, height: int = 420, positions=None):
    """Suchbaum. Mit `current` sind spätere Zustände blass und der aktuelle umrandet."""
    positions = positions or tree_positions(nodes)
    fig = go.Figure()
    small = len(nodes) <= 40
    for node in nodes:
        if node.parent is None:
            continue
        x0, d0 = positions[node.parent]
        x1, d1 = positions[node.number]
        faded = current is not None and node.number > current
        fig.add_trace(go.Scatter(x=[x0, x1], y=[-d0, -d1], mode="lines", hoverinfo="skip", showlegend=False,
                                 line=dict(color="rgba(128,128,128,0.2)" if faded else "rgba(128,128,128,0.7)", width=1.5)))
        if small and node.edge:
            fig.add_annotation(x=x0 + 0.62 * (x1 - x0), y=-(d0 + 0.62 * (d1 - d0)), text=node.edge, showarrow=False,
                               font=dict(size=10), bgcolor="rgba(255,255,255,0.85)", opacity=0.35 if faded else 1.0)
    seen = []
    for status in C.STATUS_COLORS:
        group = [n for n in nodes if n.status == status]
        if not group:
            continue
        seen.append(status)
        fig.add_trace(go.Scatter(
            x=[positions[n.number][0] for n in group], y=[-positions[n.number][1] for n in group],
            mode="markers+text" if small else "markers", name=C.STATUS_LABELS[status],
            text=[n.label for n in group], textposition="bottom center", textfont=dict(size=10),
            marker=dict(size=13 if small else 8, color=C.STATUS_COLORS[status],
                        opacity=[0.25 if current is not None and n.number > current else 1.0 for n in group],
                        line=dict(width=[3 if n.number == current else 0 for n in group], color="#111111")),
            hovertext=[n.hover for n in group], hovertemplate="%{hovertext}<extra></extra>"))
    deepest = max((d for _, d in positions.values()), default=0)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, range=[-deepest - 0.7, 0.4])
    return _base(fig, height)


def build_depth_profile(counts_a, name_a: str, counts_b, name_b: str, unit: str = "Zustände"):
    """Zustände je Tiefe für zwei Suchen nebeneinander (für große Bäume)."""
    depths = sorted(set(counts_a) | set(counts_b))
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[str(d) for d in depths], y=[counts_a.get(d, 0) for d in depths], name=name_a, marker_color=C.COLOR_LINE))
    fig.add_trace(go.Bar(x=[str(d) for d in depths], y=[counts_b.get(d, 0) for d in depths], name=name_b, marker_color=C.COLOR_FRACTION))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Tiefe")
    fig.update_yaxes(title_text=unit)
    return _base(fig, 320)


# ------------------------------------------------------------------------------------------------------------------ Leitern

def build_ladder_bars(rows: dict[str, tuple[int, int, bool]], labels: dict[str, str]):
    """Knoten je Stufe dieser Instanz (logarithmisch)."""
    stages = list(rows)
    values = [max(rows[s][0], 0.5) for s in stages]
    texts = [("≥ " if rows[s][2] else "") + f"{fmt_int(rows[s][0])} Knoten, {fmt_int(rows[s][1])} LPs" for s in stages]
    fig = go.Figure(go.Bar(y=[labels[s] for s in stages], x=values, orientation="h", marker_color=C.COLOR_LINE, text=texts,
                           textposition="auto", hovertext=texts, hovertemplate="%{y}: %{hovertext}<extra></extra>"))
    fig.update_xaxes(type="log", title_text="Knoten (logarithmisch)")
    fig.update_yaxes(autorange="reversed")
    return _base(fig, 70 + 48 * len(stages), legend=False)


def build_seed_bars(values, seeds, median_value: float, title: str):
    """Vorgerechnete Knoten je Zufalls-Seed für eine Stufe, mit Median."""
    fig = go.Figure(go.Bar(x=[str(s) for s in seeds], y=values, marker_color=C.COLOR_LINE,
                           hovertemplate="Seed %{x}: %{y} Knoten<extra></extra>", name=title))
    fig.add_hline(y=median_value, line_dash="dot", line_color=C.COLOR_FRACTION,
                  annotation_text=f"Median {fmt_dec(median_value, 1)}", annotation_position="top left")
    fig.update_xaxes(title_text="Zufalls-Seed")
    fig.update_yaxes(title_text="Knoten", type="log")
    return _base(fig, 320, legend=False)


def build_scatter(live: list[tuple[str, int, int]], frozen: list[tuple[str, float, float]] | None = None):
    """Knoten gegen LPs je Strategie: gefüllt diese Instanz, hohl die vorgerechneten Mediane."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[p[2] for p in live], y=[max(p[1], 0.5) for p in live], mode="markers+text",
                             text=[p[0] for p in live], textposition="top center", name="diese Instanz",
                             marker=dict(size=12, color=C.COLOR_LINE),
                             hovertext=[f"{p[0]}: {fmt_int(p[1])} Knoten, {fmt_int(p[2])} LPs" for p in live],
                             hovertemplate="%{hovertext}<extra></extra>"))
    if frozen:
        fig.add_trace(go.Scatter(x=[p[2] for p in frozen], y=[max(p[1], 0.5) for p in frozen], mode="markers", name="Median über 10 Zufalls-Seeds",
                                 marker=dict(size=13, color=PLAIN, line=dict(color=C.COLOR_FRACTION, width=2)),
                                 hovertext=[f"{p[0]} (Median): {fmt_dec(p[1], 1)} Knoten, {fmt_dec(p[2], 1)} LPs" for p in frozen],
                                 hovertemplate="%{hovertext}<extra></extra>"))
    fig.update_xaxes(title_text="gelöste LPs", rangemode="tozero")
    fig.update_yaxes(title_text="Knoten (logarithmisch)", type="log")
    return _base(fig, 420)


def build_integral_bars(rows: list[tuple[str, int, int]], highlight: str | None):
    """Anteil ganzzahliger Wurzel-Ecken je Familie: (Name, Zahl, von)."""
    names = [r[0] for r in rows]
    fig = go.Figure(go.Bar(y=names, x=[100 * r[1] / r[2] for r in rows], orientation="h",
                           marker_color=[C.COLOR_CHOSEN if n == highlight else C.COLOR_OTHER for n in names],
                           text=[f"{r[1]} von {r[2]}" for r in rows], textposition="outside",
                           hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_xaxes(title_text="ganzzahlig (% der Instanzen)", range=[0, 118])
    fig.update_yaxes(autorange="reversed")
    return _base(fig, 70 + 36 * len(rows), legend=False)


def build_gap_line(gaps: list[int], counts: list[int], current: int | None):
    """Ganzzahlige Wurzel-Ecken (von 100) über die Zahl der Lückenoptionen."""
    fig = go.Figure(go.Scatter(x=[str(g) for g in gaps], y=counts, mode="lines+markers+text", text=[str(c) for c in counts],
                               textposition="top center", line=dict(color=C.COLOR_LINE, width=3),
                               marker=dict(size=[15 if g == current else 8 for g in gaps]),
                               hovertemplate="%{x} Lückenoptionen: %{y} von 100<extra></extra>"))
    fig.update_xaxes(title_text="zusätzliche Optionen mit Lücke", type="category")
    fig.update_yaxes(title_text="ganzzahlig (von 100)", range=[0, 112])
    return _base(fig, 320, legend=False)
