"""Jede README-Zahl. Zwei Schichten: (1) README-Text gegen die vorgerechneten Zählungen (gwu_tables.json), (2) Zählungen
gegen neu gerechnete Läufe. Exakt verglichen wird, was nur an Kosten, LP-Werten und den eingefrorenen Wurzelpreisen hängt;
was von der gefundenen LP-Ecke abhängt (faule LP-Zahlen, Ganzzahl-Stopp, Ryan-Foster, Ganzzahligkeit außer bei
Intervallen), gilt mit Band. Alles Übrige rechnet `python tools/gwu_make_tables.py --check` vollständig nach."""

import json
from pathlib import Path

import pytest

import gwu_constants as C
import gwu_evaluation as E
import gwu_instanzen as I
import gwu_lp as L
import gwu_ryanfoster as RF
import gwu_suche as S
import readme_zeilen as R

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
T = json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))
SEEDS = C.LADDER_SEEDS


def has(*parts):
    for part in parts:
        assert part in README, part


def med(n, key, field="nodes"):
    return E.med(T["ladder"][str(n)][key][field])


# ----------------------------------------------------------------------------------------------- README gegen Tabellen

@pytest.mark.parametrize("builder", [R.ladder_rows, R.depth_rows, R.start_rows, R.order_rows, R.integral_rows, R.rf_rows])
def test_tabellen_des_readme_stehen_wie_vorgerechnet(builder):
    for row in builder(T):
        assert row in README, row


def test_handtabelle_des_readme_wird_neu_gerechnet():
    for row in R.hand_rows():
        assert row in README, row


def test_kernbotschaft():
    has(f"von {E.fmt_med(med(15, 'anteil'))} (Anteilsschranke) über {E.fmt_int(med(15, 'wurzel'))}",
        f"auf {E.fmt_med(med(15, 'lp'))} (LP an jedem Zustand, {E.fmt_int(med(15, 'lp', 'lps'))} LPs)",
        "10 ausgedachten Tourinstanzen mit 15 Kunden (575 Optionen)")
    assert T["ladder"]["15"]["options"] == 575
    low, high = E.lazy_savings(T)
    has(f"{E.fmt_dec(100 * low, 1)} bis {E.fmt_pct(high)} weniger LPs")
    assert (round(100 * low, 1), round(100 * high, 1)) == (76.0, 96.8)


def test_optionszahlen():
    assert [T["ladder"][n]["options"] for n in ("9", "12", "15", "18")] == [129, 298, 575, 987]
    assert T["limit"]["options"] == 1561
    has("129, 298, 575, 987 und 1 561 Optionen")


def test_ohne_kuerzen():
    values = [T["ladder"][n]["no_bound_formula"] for n in ("9", "12", "15", "18")]
    assert values == [S.knoten_ohne_kuerzen(n) for n in (9, 12, 15, 18)]
    assert T["ladder"]["9"]["keine"]["nodes"] == [25935] * 10
    has("25 935 Knoten in jeder Instanz", "3 447 300, 699 802 059 und 200 219 931 639")


def test_wurzelpreise_gegen_anteil_und_maximum():
    fewer = {n: E.count_fewer(T["ladder"][n]["wurzel"]["nodes"], T["ladder"][n]["anteil"]["nodes"]) for n in T["ladder"]}
    more = {n: E.count_fewer(T["ladder"][n]["anteil"]["nodes"], T["ladder"][n]["wurzel"]["nodes"]) for n in T["ladder"]}
    assert fewer == {"9": 8, "12": 10, "15": 10, "18": 9} and more == {"9": 0, "12": 0, "15": 0, "18": 1}
    has("weniger Knoten in 8 von 10 Instanzen bei 9 Kunden (2 gleich), in 10 von 10 bei 12 und 15 Kunden, in 9 von 10 bei 18")
    for row in T["ladder"].values():
        assert all(b <= min(a, w) for a, b, w in zip(row["anteil"]["nodes"], row["beide"]["nodes"], row["wurzel"]["nodes"]))
    has("in allen 40 Instanzen höchstens so viele Knoten wie jede der beiden")
    assert E.aborted_count(T["ladder"]["18"]["anteil"]) == 1
    assert sum(E.aborted_count(b) for r in T["ladder"].values() for b in r.values() if isinstance(b, dict)) == 1
    assert C.LADDER_NODE_LIMIT == 3_000_000
    has("Der Anteil brach bei 18 Kunden in einer Instanz nach 3 000 000 Knoten ab")


def test_faul_und_ganzzahl_stopp():
    assert all(r["lp"]["nodes"] == r["lp_faul"]["nodes"] for r in T["ladder"].values())
    assert all(r["lp_stopp"]["nodes"] == r["lp_faul_stopp"]["nodes"] for r in T["ladder"].values())
    shares = [1 - s / f for r in T["ladder"].values() for f, s in zip(r["lp"]["lps"], r["lp_stopp"]["lps"])]
    assert (round(100 * min(shares), 1), round(100 * max(shares), 1)) == (5.1, 99.9)
    has("je Instanz 76,0 bis 96,8 % weniger LPs", "je Instanz 5,1 bis 99,9 % weniger LPs")
    assert med(18, "lp_stopp") < med(15, "lp_stopp")
    has("Mit Stopp liegt der Median bei 18 Kunden unter dem bei 15 Kunden")


def test_tiefengrenze():
    assert E.med(T["depth"]["d2"]["lps"]) == 107 > med(15, "lp_faul", "lps")
    has(f"(Median {E.fmt_med(med(15, 'lp'))} Knoten) mit im Median {E.fmt_med(med(15, 'lp_faul', 'lps'))} LPs",
        f"schon die Tiefengrenze 2 braucht 107 LPs und im Median {E.fmt_med(E.med(T['depth']['d2']['nodes']))} Knoten")


def test_startloesung():
    start = T["start"]
    excess = start["greedy_excess"]
    has(f"im Median {E.fmt_pct(E.med(excess))} über dem Optimum ({E.fmt_dec(100 * min(excess), 1)} bis {E.fmt_pct(max(excess))}) "
        f"und war es in {start['greedy_optimal']} von 10 Instanzen")
    greedy = {k: E.factor_range(start[k]["keine"]["nodes"], start[k]["gierig"]["nodes"]) for k in ("anteil", "wurzel", "lp")}
    known = {k: E.factor_range(start[k]["keine"]["nodes"], start[k]["optimum"]["nodes"]) for k in ("anteil", "wurzel", "lp")}
    has(f"im Median {E.fmt_dec(greedy['anteil'][1], 2)} (Anteil), {E.fmt_dec(greedy['wurzel'][1], 2)} (Wurzelpreise) und "
        f"{E.fmt_dec(greedy['lp'][1], 2)} (LP), höchstens {E.fmt_dec(greedy['anteil'][2], 2)}, "
        f"{E.fmt_dec(greedy['wurzel'][2], 2)} und {E.fmt_dec(greedy['lp'][2], 2)}")
    has(f"Faktor je Instanz im Median {E.fmt_dec(known['anteil'][1], 2)} (Anteil), {E.fmt_dec(known['wurzel'][1], 1)} "
        f"(Wurzelpreise) und {E.fmt_dec(known['lp'][1], 1)} (LP)")
    for key, block in start.items():
        if isinstance(block, dict):
            assert all(g <= n and o <= g for n, g, o in zip(block["keine"]["nodes"], block["gierig"]["nodes"],
                                                             block["optimum"]["nodes"])), key


def test_reihenfolge():
    order = T["order"]
    assert sum(E.count_fewer(order[k]["kosten"]["nodes"], order[k]["nummer"]["nodes"]) for k in order) == 30
    factors = [E.factor_range(order[k]["nummer"]["nodes"], order[k]["kosten"]["nodes"]) for k in order]
    low, high = min(f[0] for f in factors), max(f[2] for f in factors)
    assert (round(low, 1), round(high)) == (1.6, 137)
    has("in 30 von 30 Paaren weniger Knoten (je Instanz 1,6- bis 137-mal weniger)")
    wins = [E.count_fewer(order[k]["reduziert"]["nodes"], order[k]["kosten"]["nodes"]) for k in ("anteil", "wurzel", "lp")]
    assert wins == [8, 9, 7]
    worst = max(1 / E.factor_range(order[k]["kosten"]["nodes"], order[k]["reduziert"]["nodes"])[0] for k in order)
    assert round(worst, 1) == 4.4
    has("in 8 (Anteil), 9 (Wurzelpreise) und 7 (LP) von 10 Instanzen", "4,4-mal so viele Knoten")
    assert all(E.med(order[k]["nummer"]["nodes"]) > 2 * E.med(order[k]["kosten"]["nodes"]) for k in order)


def test_ganzzahligkeit_texte():
    data = T["integrality"]
    assert (data["touren9"]["integral"], data["touren18"]["integral"], data["zufall24"]["integral"]) == (65, 27, 3)
    has("von 65 (9 Kunden) auf 27 von 100 (18 Kunden)", "nur in 3 von 100 ganzzahlig")
    assert 100 - data["luecke1"]["integral"] == 4
    has("nur in 4 von 100 Instanzen")
    t15 = data["touren15"]
    assert (t15["fractional"], t15["ceil_hits"]) == (69, 3)
    has("Bei den 69 gebrochenen Tourinstanzen mit 15 Kunden", "das Optimum nur in 3")
    assert data["zweier15"]["frac_values"] == [0.5]
    has("kam als gebrochener Wert nur 1/2 vor")
    assert data["zweier15"]["ipm_different"] == 3
    assert [data[k]["ipm_different"] for k in ("touren15", "zufall24", "intervalle24", "umnummeriert24")] == [0] * 4
    has("urteilte bei den Zweiertouren in 3 von 100 Instanzen anders")


def test_dualpreiswahl():
    dual = T["dual_choice"]
    assert dual["simplex"] == T["ladder"]["15"]["wurzel"]["nodes"]
    assert (dual["simplex"][2], dual["ipm"][2], dual["simplex"][6], dual["ipm"][6]) == (4380, 1947, 2315, 4497)
    has("Seed 3: 4 380 gegen 1 947", "Seed 7: 2 315 gegen 4 497",
        f"Mediane {E.fmt_med(E.med(dual['simplex']))} gegen {E.fmt_med(E.med(dual['ipm']))}")


def test_ryan_foster_texte():
    counts = {k: E.rf_counts(T["ryan_foster"][k]) for k in T["ryan_foster"]}
    assert [counts[k][0] for k in ("touren12", "touren15", "touren18")] == [5, 6, 3]
    assert all(counts[k][1] == 0 for k in ("touren12", "touren15", "touren18"))
    assert counts["zufall24"][:2] == (4, 6)
    has("weniger in 5, 6 und 3 von 10 (12, 15 und 18 Kunden), sonst gleich viele",
        "in 4 Instanzen weniger und in 6 mehr", "richtig sind 5, 6 und 3 weniger, der Rest gleich", "Maximum 43 statt 83")
    assert max(T["ryan_foster"]["touren15"]["rf"]["lps"]) == 43


def test_grenzen_bei_21_kunden():
    limit = T["limit"]
    assert E.aborted_count(limit["wurzel_reduziert"]) == 2 and max(limit["wurzel_reduziert"]["nodes"]) == 1_000_000
    assert E.aborted_count(limit["faul_stopp"]) == 0 and E.aborted_count(limit["rf"]) == 0
    has("in 2 von 10 Instanzen nach 1 000 000 Knoten ab",
        f"(höchstens {E.fmt_int(max(limit['faul_stopp']['lps']))} LPs)", f"(höchstens {E.fmt_int(max(limit['rf']['lps']))} LPs)")


def test_preset_hilfe_zweiertouren():
    assert 100 - T["integrality"]["zweier15"]["integral"] == 88
    assert "In 88 von 100 vorgerechneten Instanzen" in C.PRESET_HELP["Nur Zweiertouren"]


def test_korrekturen():
    has("bei 12 Kunden im Median 452 835,5 Knoten", "ganz ohne Kürzen sind es 3 447 300",
        "15 Kunden: Median 51,5 statt 52,5; Handbeispiel 4 statt 5, mit Stopp 2 statt 3",
        "15 Kunden: 574,5 auf 255,5 Knoten, 18 Kunden: 1 055 auf 77")
    assert (med(12, "teilkosten"), med(15, "lp_faul", "lps")) == (452835.5, 51.5)
    assert (med(15, "lp"), med(15, "lp_stopp"), med(18, "lp"), med(18, "lp_stopp")) == (574.5, 255.5, 1055, 77)
    assert RF.ryan_foster(I.zufallskosten(24, 1, 120)).lps == T["ryan_foster"]["zufall24"]["rf"]["lps"][0]
    assert 180 <= T["ryan_foster"]["zufall24"]["rf"]["lps"][0] <= 240
    has("Zufallskosten, Seed 1: 211 statt 107")


def test_fuenferring_texte(ring):
    from gwu_core import solve
    from gwu_schranken import reduzierte_kosten

    found = solve(ring.problem, store_limit=None).found
    root = S.wurzel_lp(ring)
    assert len(found) == 11 and min(map(ring.cost, found)) == 21 and root.wert == pytest.approx(20)
    rc = reduzierte_kosten([root.y[i] for i in range(5)], ring.problem.options, ring.costs)
    assert [round(v, 6) for v in rc] == [2, 3, 1, 3, 2, 0, 0, 0, 0, 0]
    has("11 exakte Überdeckungen, billigste 21", "Dualpreise (4, 3, 5, 4, 4)", "an der Wurzel 19",
        "Reduzierte Kosten 2, 3, 1, 3, 2", "Anteilsschranke besser als die Wurzelpreise** (8 gegen 11 Knoten)",
        "Ryan-Foster braucht 3 Verzweigungsknoten und 3 LPs")


# ----------------------------------------------------------------------------------------------- Tabellen neu gerechnet

def frozen_root(kp, n, seed):
    """Die Wurzel-LP mit den eingefrorenen Dualpreisen: damit sind Läufe mit Wurzelpreisen exakt wiederholbar."""
    fresh = S.wurzel_lp(kp)
    y = T["root_duals"][f"{n}/{seed}"]
    assert sum(y) == pytest.approx(fresh.wert, abs=1e-6)
    assert all(sum(y[i] for i in o) <= c + 1e-6 for o, c in zip(kp.problem.options, kp.costs))
    return L.LPErgebnis(fresh.wert, fresh.x, dict(enumerate(y)))


def close(measured, frozen, rel=0.25, absolute=3):
    """Band für löserabhängige Zählungen: Summe über die Instanzen."""
    assert abs(sum(measured) - sum(frozen)) <= max(rel * sum(frozen), absolute), (measured, frozen)


@pytest.mark.parametrize("n", [9, 12, 15])
def test_leiter_neu_gerechnet(n):
    row = T["ladder"][str(n)]
    exact = {"anteil": [], "wurzel": [], "beide": [], "lp": [], "lp_faul": []}
    lazy_lps, stop_nodes, stop_lps, lazy_stop_lps = [], [], [], []
    for index, seed in enumerate(SEEDS):
        kp = I.touren(n, seed)
        root = frozen_root(kp, n, seed)
        optimum = row["optimum"][index]
        assert root.wert == pytest.approx(row["root_lp"][index], abs=1e-6)
        for key, nodes in exact.items():
            result = S.suche(kp, key, wurzel=root if key in S.WURZEL_PREISE_NOETIG else None)
            assert result.wert == optimum
            nodes.append(result.knoten)
            if key == "lp":
                assert result.lps == row["lp"]["lps"][index]
            if key == "lp_faul":
                lazy_lps.append(result.lps)
        stop = S.suche(kp, "lp", ganz_stopp=True)
        lazy_stop = S.suche(kp, "lp_faul", ganz_stopp=True, wurzel=root)
        assert stop.wert == lazy_stop.wert == optimum
        stop_nodes.append(stop.knoten)
        stop_lps.append(stop.lps)
        lazy_stop_lps.append(lazy_stop.lps)
    for key, nodes in exact.items():
        assert nodes == row[key]["nodes"], key
    close(lazy_lps, row["lp_faul"]["lps"])
    close(stop_nodes, row["lp_stopp"]["nodes"])
    close(stop_lps, row["lp_stopp"]["lps"])
    close(lazy_stop_lps, row["lp_faul_stopp"]["lps"])


def test_teilkosten_neu_gerechnet():
    assert [S.suche(I.touren(9, s), "teilkosten").knoten for s in SEEDS] == T["ladder"]["9"]["teilkosten"]["nodes"]
    assert [S.suche(I.touren(12, s), "teilkosten").knoten for s in (1, 2, 3)] == T["ladder"]["12"]["teilkosten"]["nodes"][:3]


def test_stichprobe_18_kunden():
    row = T["ladder"]["18"]
    for index, seed in enumerate(SEEDS[:3]):
        kp = I.touren(18, seed)
        result = S.suche(kp, "beide", wurzel=frozen_root(kp, 18, seed))
        assert (result.knoten, result.wert) == (row["beide"]["nodes"][index], row["optimum"][index])


def test_tiefenreihe_startloesung_und_reihenfolge_neu_gerechnet():
    for index, seed in enumerate(SEEDS[:2]):
        kp = I.touren(15, seed)
        optimum = T["ladder"]["15"]["optimum"][index]
        greedy = S.gieriger_start(kp)[0]
        assert (greedy - optimum) / optimum == pytest.approx(T["start"]["greedy_excess"][index])
        for d in (2, 4):
            result = S.suche(kp, "lp", lp_tiefe=d)
            assert (result.knoten, result.lps) == (T["depth"][f"d{d}"]["nodes"][index], T["depth"][f"d{d}"]["lps"][index])
        for name, value in (("gierig", greedy), ("optimum", optimum)):
            assert S.suche(kp, "anteil", start=value).knoten == T["start"]["anteil"][name]["nodes"][index]
            assert S.suche(kp, "lp", start=value).knoten == T["start"]["lp"][name]["nodes"][index]
        assert S.suche(kp, "anteil", "nummer").knoten == T["order"]["anteil"]["nummer"]["nodes"][index]
        assert S.suche(kp, "lp", "nummer").knoten == T["order"]["lp"]["nummer"]["nodes"][index]


def test_ryan_foster_12_kunden_neu_gerechnet():
    rf, lazy = [], []
    for seed in SEEDS:
        kp = I.touren(12, seed)
        rf.append(RF.ryan_foster(kp).lps)
        lazy.append(S.suche(kp, "lp_faul", ganz_stopp=True).lps)
    block = T["ryan_foster"]["touren12"]
    close(rf, block["rf"]["lps"], rel=0.3, absolute=6)
    close(lazy, block["item_faul_stopp"]["lps"], rel=0.3, absolute=6)
    assert E.count_fewer(lazy, rf) <= 1                              # "nie mehr als faul", eine Instanz Spielraum


@pytest.mark.parametrize("name, build, tolerance", [
    ("intervalle24", lambda s: I.intervalle(24, s), 0),
    ("umnummeriert24", lambda s: I.umnummeriert(I.intervalle(24, s), s), 0),
    ("luecke1", lambda s: I.mit_luecken(24, s, 1), 3),
    ("luecke32", lambda s: I.mit_luecken(24, s, 32), 8),
    ("zufall24", lambda s: I.zufallskosten(24, s, 120), 4),
    ("touren9", lambda s: I.touren(9, s), 8),
])
def test_ganzzahligkeit_neu_gerechnet(name, build, tolerance):
    count = sum(L.ist_ganzzahlig(S.wurzel_lp(build(s)).x) for s in C.INTEGRAL_SEEDS)
    assert abs(count - T["integrality"][name]["integral"]) <= tolerance


def test_tabellen_sind_vollstaendig():
    assert set(T) == {"ladder", "root_duals", "depth", "start", "order", "ryan_foster", "integrality", "dual_choice", "limit"}
    assert set(T["integrality"]) == set(R.INTEGRAL_LABELS)
    assert len(T["root_duals"]) == 40
    for row in T["ladder"].values():
        assert all(len(v["nodes"]) == 10 for v in row.values() if isinstance(v, dict))
