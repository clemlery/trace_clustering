"""Weighted quality of a clustering and aggregation of operator counts."""

from tcsm.clustering import small_cluster_stats
from tcsm.discovery import OP_KEYS


def weighted_mean(sizes, values):
    """sum_i (n_i / N) * v_i with N = sum_i n_i."""
    n = sum(sizes)
    return sum(s / n * v for s, v in zip(sizes, values))


def summarize(log_name, measure, k, cluster_results, n_cases, runtime_s):
    """Summary row of one clustering from its per-cluster results.

    ``cluster_results`` is a list of dicts with keys n, fitness, precision,
    ops_* (one per cluster). Operator counts are summed over the clusters'
    models; ``ops_total_mean_per_cluster`` is the mean number of operators per model.
    """
    sizes = [c["n"] for c in cluster_results]
    n_single, share_small = small_cluster_stats(sizes, n_cases)
    row = {
        "log": log_name,
        "measure": measure,
        "k": k,
        "n_clusters": len(sizes),
        "n_cases": n_cases,
        "WF": weighted_mean(sizes, [c["fitness"] for c in cluster_results]),
        "WP": weighted_mean(sizes, [c["precision"] for c in cluster_results]),
        "n_singletons": n_single,
        "share_small_clusters": share_small,
        "cluster_sizes": "|".join(str(s) for s in sorted(sizes, reverse=True)),
    }
    for key in OP_KEYS:
        row[f"ops_{key}"] = sum(c[f"ops_{key}"] for c in cluster_results)
    row["ops_total"] = sum(c["ops_total"] for c in cluster_results)
    row["ops_total_mean_per_cluster"] = row["ops_total"] / len(sizes)
    row["runtime_s"] = runtime_s
    return row
