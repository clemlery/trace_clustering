"""Agglomerative hierarchical clustering on a precomputed distance matrix."""

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform


def hierarchical_partitions(d, k_values, method):
    """Cut the dendrogram of ``d`` into k clusters for each k (criterion ``maxclust``).

    Returns {k: labels} with labels in 1..n_clusters. ``fcluster`` may return
    fewer than k clusters (ties in merge heights); the caller records the
    actual number.
    """
    if method == "ward":
        raise ValueError("ward linkage requires Euclidean distances and is not allowed")
    z = linkage(squareform(d, checks=True), method=method)
    return {k: fcluster(z, t=k, criterion="maxclust") for k in k_values}


def clusters_from_labels(case_ids, labels):
    """{cluster_label: [case ids]} sorted by label."""
    out = {}
    for cid, lab in zip(case_ids, labels):
        out.setdefault(int(lab), []).append(cid)
    return dict(sorted(out.items()))


def small_cluster_stats(sizes, n_total):
    """Number of singletons and share of cases in clusters of size <= 2."""
    sizes = np.asarray(sizes)
    return int(np.sum(sizes == 1)), float(sizes[sizes <= 2].sum() / n_total)
