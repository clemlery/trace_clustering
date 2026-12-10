"""WF / WP and small-cluster statistics on a toy example computable by hand."""

import pytest

from tcsm.clustering import clusters_from_labels, small_cluster_stats
from tcsm.discovery import count_operators
from tcsm.evaluation import summarize, weighted_mean


def _cluster(n, f, p, loop=0, xor=0, par=0, seq=0):
    return {"n": n, "fitness": f, "precision": p, "ops_loop": loop, "ops_xor": xor,
            "ops_parallel": par, "ops_sequence": seq, "ops_other": 0,
            "ops_total": loop + xor + par + seq}


def test_weighted_mean_by_hand():
    # N = 10: 6/10 * 0.5 + 3/10 * 1.0 + 1/10 * 0.0 = 0.6
    assert weighted_mean([6, 3, 1], [0.5, 1.0, 0.0]) == pytest.approx(0.6)


def test_summary_by_hand():
    clusters = [_cluster(6, 1.0, 0.5, loop=1, seq=2),
                _cluster(3, 0.9, 1.0, xor=1, seq=1),
                _cluster(1, 1.0, 1.0, seq=1)]
    row = summarize("toy", "agg_c", 3, clusters, 10, 0.0)
    assert row["WF"] == pytest.approx(0.6 * 1.0 + 0.3 * 0.9 + 0.1 * 1.0)   # 0.97
    assert row["WP"] == pytest.approx(0.6 * 0.5 + 0.3 * 1.0 + 0.1 * 1.0)   # 0.70
    assert row["n_singletons"] == 1
    assert row["share_small_clusters"] == pytest.approx(0.1)
    assert row["cluster_sizes"] == "6|3|1"
    assert (row["ops_loop"], row["ops_xor"], row["ops_sequence"], row["ops_total"]) == (1, 1, 4, 6)
    assert row["ops_total_mean_per_cluster"] == pytest.approx(2.0)


def test_small_cluster_stats():
    assert small_cluster_stats([5, 2, 1, 1, 1], 10) == (3, 0.5)


def test_clusters_from_labels():
    assert clusters_from_labels(["a", "b", "c"], [2, 1, 2]) == {1: ["b"], 2: ["a", "c"]}


def test_count_operators():
    from pm4py.objects.process_tree.utils.generic import parse
    tree = parse("->( 'a', X( 'b', tau ), *( 'c', tau ), +( 'd', 'e' ) )")
    ops = count_operators(tree)
    assert ops == {"loop": 1, "xor": 1, "parallel": 1, "sequence": 1, "other": 0}
