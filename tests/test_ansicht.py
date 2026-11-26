"""Abbildungen: Baumlagen, Segmente, Linienzüge, feste Achsen."""

import gwu_instanzen as I
import gwu_ryanfoster as RF
import gwu_suche as S
import gwu_visualization as V


def test_baumlagen_blaetter_nebeneinander_eltern_mittig():
    nodes = [V.TreeNode(1, None, "verzweigt", "", "", ""), V.TreeNode(2, 1, "verzweigt", "", "", ""),
             V.TreeNode(3, 2, "sackgasse", "", "", ""), V.TreeNode(4, 2, "sackgasse", "", "", ""),
             V.TreeNode(5, 1, "geschnitten", "", "", "")]
    assert V.tree_positions(nodes) == {1: (1.25, 0), 2: (0.5, 1), 3: (0.0, 2), 4: (1.0, 2), 5: (2.0, 1)}


def test_segmente():
    assert V.segments((5, 1, 2, 3, 7)) == [(1, 3), (5, 5), (7, 7)]


def test_tourlinie_beginnt_und_endet_am_depot():
    kp = I.touren(6, 1)
    path = V.tour_path(kp, kp.m - 1)
    assert path[0] == path[-1] == I.DEPOT and len(path) == 5


def axes_fixed(fig):
    layout = fig.to_dict()["layout"]
    axes = [value for key, value in layout.items() if key.startswith(("xaxis", "yaxis"))]
    return axes and all(a.get("fixedrange") for a in axes)


def test_alle_abbildungen_haben_gesperrte_achsen():
    ring, tours, intervals = I.fuenferring(), I.touren(6, 1), I.intervalle(8, 1)
    result = S.suche(ring, "lp", max_bilder=100)
    rf = RF.ryan_foster(ring, max_bilder=10)
    figures = [
        V.build_instance(ring, {5: 0.5, 0: 1.0}), V.build_instance(tours, {0: 1.0, 20: 0.5}),
        V.build_instance(intervals, {0: 1.0, 3: 0.25}),
        V.build_tree(V.algorithm_x_nodes(ring, result.bilder), current=2), V.build_tree(V.rf_nodes(ring, rf.bilder)),
        V.build_depth_profile({0: 1, 1: 3}, "a", {0: 1}, "b"),
        V.build_ladder_bars({"anteil": (8, 0, False), "lp": (0, 1, True)}, {"anteil": "A", "lp": "B"}),
        V.build_seed_bars([1, 2], [1, 2], 1.5, "t"), V.build_scatter([("a", 1, 0)], [("b", 2.0, 1.0)]),
        V.build_integral_bars([("x", 3, 100)], "x"), V.build_gap_line([0, 1], [100, 96], 1),
    ]
    assert all(axes_fixed(f) for f in figures)


def test_zeilen_der_auswahl_und_beschriftung():
    ring = I.fuenferring()
    assert V.option_label(ring, 5) == "o6 {1, 2}"
    assert V.selection_rows(ring, {5: 0.5}) == [{"Option": "o6", "Items": "1, 2", "Kosten": 7, "Wert x": "0,5"}]


def test_gebrochene_optionen_sind_gestrichelt_und_beschriftet():
    ring = I.fuenferring()
    fig = V.build_instance(ring, {5: 0.5})
    assert any(t.line.dash == "dash" for t in fig.data if t.mode == "lines")
    assert [a.text for a in fig.layout.annotations] == ["0,5"]
