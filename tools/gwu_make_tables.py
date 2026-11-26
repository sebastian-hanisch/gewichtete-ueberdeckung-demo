"""Erzeugt gwu_tables.json (alle vorgerechneten Zählungen) und prüft sie mit --check.

    python tools/gwu_make_tables.py            # neu rechnen und schreiben (einige Minuten)
    python tools/gwu_make_tables.py --check    # neu rechnen und vergleichen, nichts schreiben

Alle Werte sind Zählungen (Knoten, LPs, Anteile), keine Zeiten. Jede fertige Suche wird gegen das Optimum von HiGHS (MILP)
geprüft. Die optimalen Dualpreise der Wurzel werden mit eingefroren; Läufe mit Wurzelpreisen rechnet --check mit genau diesen
Preisen nach. Werte, die davon abhängen, welche optimale LP-Lösung HiGHS liefert (siehe SOLVER_DEPENDENT), dürfen auf einer
anderen Plattform oder Version abweichen; --check meldet sie dann, bricht aber erst bei mehr als 25 % Abweichung ab."""

from __future__ import annotations

import json
import math
import statistics
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import gwu_constants as C  # noqa: E402
import gwu_instanzen as I  # noqa: E402
import gwu_lp as L  # noqa: E402
import gwu_ryanfoster as RF  # noqa: E402
import gwu_suche as S  # noqa: E402

# Schlüssel (letzter Teil des Pfads), deren Werte von der gefundenen LP-Ecke bzw. den Dualpreisen abhängen können.
SOLVER_DEPENDENT = ("lp_faul", "lp_stopp", "lp_faul_stopp", "rf", "item_lp_stopp", "item_faul_stopp", "integral", "integral_ipm",
                    "frac_values", "gap_median", "gap_max", "gap_zero", "ceil_hits", "y", "ipm", "wurzel_ipm", "wurzel_reduziert",
                    "reduziert", "faul_stopp", "ipm_different", "simplex", "max_dual_diff")


def milp_optimum(kp) -> float:
    A = L.lp_matrix(kp.problem.options, kp.n)
    r = milp(np.array(kp.costs, dtype=float), constraints=LinearConstraint(A, 1, 1), integrality=np.ones(kp.m),
             bounds=Bounds(0, 1), options={"mip_rel_gap": 0})
    if r.status == 2:
        return math.inf
    assert r.status == 0, r.message
    return round(r.fun)


def run(kp, opt, bound, order="kosten", **kwargs):
    r = S.suche(kp, bound, order, **kwargs)
    if not r.abbruch:
        assert r.wert == opt, (kp.family, bound, order, kwargs, r.wert, opt)
    return r


def pack(results) -> dict:
    return {"nodes": [r.knoten for r in results], "lps": [r.lps for r in results], "aborted": [int(r.abbruch) for r in results]}


def instances(n, seeds=C.LADDER_SEEDS):
    out = []
    for seed in seeds:
        kp = I.touren(n, seed)
        out.append((kp, milp_optimum(kp)))
    return out


def frozen_root(kp, store: dict, key: str, frozen: dict | None) -> L.LPErgebnis:
    """Die Wurzel-LP: beim Neuerzeugen von HiGHS, beim Prüfen mit den eingefrorenen Dualpreisen."""
    fresh = S.wurzel_lp(kp)
    if frozen is None:
        store[key] = [fresh.y[i] for i in range(kp.n)]
        return fresh
    y = frozen[key]
    assert abs(sum(y) - fresh.wert) < 1e-6, (key, "eingefrorene Dualpreise geben nicht den LP-Wert")
    return L.LPErgebnis(fresh.wert, fresh.x, dict(enumerate(y)))


def ladder(frozen_y) -> tuple[dict, dict]:
    table, duals = {}, {}
    for n in C.LADDER_NS:
        inst = instances(n)
        row = {"options": inst[0][0].m, "optimum": [o for _, o in inst], "no_bound_formula": S.knoten_ohne_kuerzen(n)}
        roots = [frozen_root(kp, duals, f"{n}/{seed}", frozen_y) for (kp, _), seed in zip(inst, C.LADDER_SEEDS)]
        row["root_lp"] = [r.wert for r in roots]
        if n == 9:
            full = [run(kp, o, "keine", knotenlimit=C.LADDER_NODE_LIMIT) for kp, o in inst]
            assert all(r.knoten == row["no_bound_formula"] for r in full)
            row["keine"] = pack(full)
        variants = [("teilkosten", "teilkosten", {}), ("anteil", "anteil", {}), ("wurzel", "wurzel", {}), ("beide", "beide", {}),
                    ("lp", "lp", {}), ("lp_faul", "lp_faul", {}), ("lp_stopp", "lp", {"ganz_stopp": True}),
                    ("lp_faul_stopp", "lp_faul", {"ganz_stopp": True})]
        for key, bound, kwargs in variants:
            if key == "teilkosten" and n > 12:
                continue
            results = []
            for (kp, o), root in zip(inst, roots):
                wurzel = root if bound in S.WURZEL_PREISE_NOETIG else None
                results.append(run(kp, o, bound, wurzel=wurzel, knotenlimit=C.LADDER_NODE_LIMIT, **kwargs))
            row[key] = pack(results)
        for key_all, key_lazy in (("lp", "lp_faul"), ("lp_stopp", "lp_faul_stopp")):
            assert row[key_all]["nodes"] == row[key_lazy]["nodes"], (n, key_all, "faul muss denselben Baum geben")
        table[str(n)] = row
        print(f"  Leiter n={n} fertig", flush=True)
    return table, duals


def depth_series(n=15) -> dict:
    inst = instances(n)
    out = {}
    for d in (1, 2, 3, 4, 5):
        out[f"d{d}"] = pack([run(kp, o, "lp", lp_tiefe=d) for kp, o in inst])
    return out


def start_series(n=15) -> dict:
    inst = instances(n)
    greedy = [S.gieriger_start(kp)[0] for kp, _ in inst]
    out = {"greedy_excess": [(g - o) / o for g, (_, o) in zip(greedy, inst)], "greedy_optimal": sum(g == o for g, (_, o) in zip(greedy, inst))}
    variants = {"anteil": ("anteil", {}), "wurzel": ("wurzel", {}), "lp": ("lp", {}), "lp_stopp": ("lp", {"ganz_stopp": True}),
                "lp_faul_stopp": ("lp_faul", {"ganz_stopp": True})}
    for key, (bound, kwargs) in variants.items():
        block = {}
        for name in ("keine", "gierig", "optimum"):
            results = []
            for (kp, o), g in zip(inst, greedy):
                value = {"keine": math.inf, "gierig": g, "optimum": o}[name]
                r = S.suche(kp, bound, "kosten", start=value, **kwargs)
                assert r.wert == o and not r.abbruch
                results.append(r)
            block[name] = pack(results)
        out[key] = block
    return out


def order_series(n=15) -> dict:
    inst = instances(n)
    out = {}
    for bound in ("anteil", "wurzel", "lp"):
        block = {}
        for order in S.ORDNUNGEN:
            results = [run(kp, o, bound, order) for kp, o in inst]
            block[order] = pack(results)
            block[order]["found_share"] = [r.knoten_bei_bestwert / r.knoten for r in results]
        out[bound] = block
    return out


FAMILY_BUILDERS = {
    "touren12": lambda s: I.touren(12, s),
    "touren15": lambda s: I.touren(15, s),
    "touren18": lambda s: I.touren(18, s),
    "zufall24": lambda s: I.zufallskosten(24, s, 120),
    "intervalle24": lambda s: I.intervalle(24, s),
}


def rf_series() -> dict:
    out = {}
    for name, build in FAMILY_BUILDERS.items():
        item_all, item_lazy, rf = [], [], []
        for seed in C.LADDER_SEEDS:
            kp = build(seed)
            o = milp_optimum(kp)
            item_all.append(run(kp, o, "lp", ganz_stopp=True))
            item_lazy.append(run(kp, o, "lp_faul", ganz_stopp=True))
            r = RF.ryan_foster(kp)
            assert r.wert == o and not r.abbruch
            rf.append(r)
        out[name] = {"item_lp_stopp": pack(item_all), "item_faul_stopp": pack(item_lazy),
                     "rf": {"nodes": [r.knoten for r in rf], "lps": [r.lps for r in rf], "aborted": [0] * len(rf)}}
        print(f"  Ryan-Foster {name} fertig", flush=True)
    return out


INTEGRAL_FAMILIES = {
    "touren9": lambda s: I.touren(9, s),
    "touren12": lambda s: I.touren(12, s),
    "touren15": lambda s: I.touren(15, s),
    "touren18": lambda s: I.touren(18, s),
    "zweier15": lambda s: I.touren(15, s, kmax=2),
    "zufall24": lambda s: I.zufallskosten(24, s, 120),
    "intervalle24": lambda s: I.intervalle(24, s),
    "umnummeriert24": lambda s: I.umnummeriert(I.intervalle(24, s), s),
    **{f"luecke{k}": (lambda s, k=k: I.mit_luecken(24, s, k)) for k in C.GAP_CHOICES},
}
IPM_FAMILIES = ("touren15", "zweier15", "zufall24", "intervalle24", "umnummeriert24")


def integrality_series() -> dict:
    out = {}
    for name, build in INTEGRAL_FAMILIES.items():
        count = ipm = ceil_hits = gap_zero = different = 0
        gaps, values = [], set()
        for seed in C.INTEGRAL_SEEDS:
            kp = build(seed)
            opt = milp_optimum(kp)
            r = S.wurzel_lp(kp)
            assert r.wert <= opt + 1e-6
            integral = L.ist_ganzzahlig(r.x)
            count += integral
            if integral:
                assert abs(r.wert - opt) < 1e-6
            else:
                values.update(round(v, 4) for v in r.x.values() if 1e-7 < v < 1 - 1e-7)
                gaps.append((opt - r.wert) / opt)
                gap_zero += (opt - r.wert) < 1e-6
                ceil_hits += math.ceil(r.wert - 1e-6) == opt
            if name in IPM_FAMILIES:
                other = S.wurzel_lp(kp, "highs-ipm")
                assert abs(other.wert - r.wert) < 1e-5
                second = L.ist_ganzzahlig(other.x, 1e-6)
                ipm += second
                different += second != integral
        row = {"integral": count, "runs": len(C.INTEGRAL_SEEDS), "fractional": len(C.INTEGRAL_SEEDS) - count, "gap_zero": gap_zero,
               "ceil_hits": ceil_hits, "gap_median": statistics.median(gaps) if gaps else None,
               "gap_max": max(gaps) if gaps else None, "frac_values": sorted(values) if len(values) <= 6 else len(values)}
        if name in IPM_FAMILIES:
            row["integral_ipm"] = ipm
            row["ipm_different"] = different
        out[name] = row
        print(f"  Ganzzahligkeit {name}: {count} von {row['runs']}", flush=True)
    return out


def dual_choice_series(n=15) -> dict:
    """Wurzelpreise aus Simplex gegen Wurzelpreise aus dem Innere-Punkte-Verfahren: gleiche Schranke an der Wurzel,
    andere Knotenzahlen."""
    inst = instances(n)
    simplex, ipm, diff = [], [], []
    for kp, o in inst:
        a, b = S.wurzel_lp(kp), S.wurzel_lp(kp, "highs-ipm")
        simplex.append(run(kp, o, "wurzel", wurzel=a).knoten)
        ipm.append(run(kp, o, "wurzel", wurzel=b).knoten)
        diff.append(max(abs(a.y[i] - b.y[i]) for i in range(kp.n)))
    return {"simplex": simplex, "ipm": ipm, "max_dual_diff": diff}


def limit_series(n=C.LIMIT_N) -> dict:
    """n = 21, nur vorgerechnet: Wurzelpreise (Reihenfolge reduzierte Kosten) bis 1 000 000 Knoten, faul mit Stopp, Ryan-Foster."""
    inst = instances(n)
    out = {"options": inst[0][0].m}
    out["wurzel_reduziert"] = pack([run(kp, o, "wurzel", "reduziert", knotenlimit=1_000_000) for kp, o in inst])
    out["faul_stopp"] = pack([run(kp, o, "lp_faul", ganz_stopp=True, knotenlimit=100_000) for kp, o in inst])
    results = []
    for kp, o in inst:
        r = RF.ryan_foster(kp, knotenlimit=5_000)
        assert r.abbruch or r.wert == o
        results.append(r)
    out["rf"] = {"nodes": [r.knoten for r in results], "lps": [r.lps for r in results], "aborted": [int(r.abbruch) for r in results]}
    return out


def build(frozen_y=None) -> dict:
    start = time.time()
    leiter, duals = ladder(frozen_y)
    tables = {"ladder": leiter, "root_duals": duals if frozen_y is None else frozen_y}
    for key, function in (("depth", depth_series), ("start", start_series), ("order", order_series), ("ryan_foster", rf_series),
                          ("integrality", integrality_series), ("dual_choice", dual_choice_series), ("limit", limit_series)):
        tables[key] = function()
        print(f"{key} fertig nach {time.time() - start:.0f} s", flush=True)
    return json.loads(json.dumps(tables))


def compare(old, new, path=""):
    """Unterschiede als (Pfad, alt, neu, löserabhängig). Gleitkommawerte gelten innerhalb von 1e-6 als gleich."""
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(set(old) | set(new)):
            yield from compare(old.get(key), new.get(key), f"{path}/{key}")
    elif not same(old, new):
        dependent = any(p in SOLVER_DEPENDENT for p in path.split("/"))
        yield path, old, new, dependent


def same(a, b) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
    return a == b


def total(value) -> float:
    if isinstance(value, list):
        return sum(v for v in value if isinstance(v, (int, float)))
    return value if isinstance(value, (int, float)) else float("nan")


def main() -> int:
    check = "--check" in sys.argv
    if not check:
        tables = build()
        C.TABLES_PATH.write_text(json.dumps(tables, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                 newline="\n")
        print(f"geschrieben: {C.TABLES_PATH}")
        return 0
    old = json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))
    new = build(frozen_y=old["root_duals"])
    differences = list(compare(old, new))
    hard = []
    for path, a, b, dependent in differences:
        ta, tb = total(a), total(b)
        within = dependent and not math.isnan(ta) and abs(ta - tb) <= 0.25 * max(abs(ta), 1)
        print(f"Abweichung {'(löserabhängig) ' if dependent else ''}{path}: {str(a)[:80]} -> {str(b)[:80]}")
        if not within:
            hard.append(path)
    print(f"GESAMT: {len(differences)} Abweichungen, davon {len(hard)} nicht erlaubt")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
