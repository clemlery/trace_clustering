"""Distance matrices between traces for Agg(C1,C2,Cg) and Agg(J1,J2,Jg).

Features are computed once per trace variant with the authors' code
(``tcsm.similarity``). The pairwise comparison is vectorised: cosine distance
on count vectors and Jaccard distance on sets, i.e. the same formulas as the
authors' ``cosineDist`` (scipy.spatial.distance.cosine) and
``jaccard_similarity``. ``check_against_authors`` compares the vectorised
values with the authors' pairwise functions on random pairs.
"""

import numpy as np
from scipy import sparse

from tcsm.similarity import COMPONENTS


def encode_variants(variants, encoding):
    """Encode activity tuples as strings of single-character symbols."""
    return ["".join(encoding[a] for a in v) for v in variants]


def variant_features(measures, encoded_variants):
    """Authors' features for each encoded variant (computed once per variant)."""
    ctx = measures.log_context(encoded_variants)
    symbols = sorted(set("".join(encoded_variants)))
    codes = {s: i + 1 for i, s in enumerate(symbols)}
    return [measures.features(v, ctx, codes) for v in encoded_variants]


def _feature_matrix(dicts, binary):
    vocab = {}
    rows, cols, vals = [], [], []
    for i, d in enumerate(dicts):
        items = ((k, 1) for k in d) if binary else d.items()
        for k, v in items:
            j = vocab.setdefault(k, len(vocab))
            rows.append(i)
            cols.append(j)
            vals.append(float(v))
    return sparse.csr_matrix((vals, (rows, cols)), shape=(len(dicts), max(len(vocab), 1)))


def component_matrix(feats, comp):
    """Distance matrix (variants x variants) for one component C1, C2, Cg, J1, J2 or Jg."""
    dicts = [f[comp] for f in feats]
    if comp.startswith("C"):
        x = _feature_matrix(dicts, binary=False)
        dot = (x @ x.T).toarray()
        norms = np.sqrt(np.diag(dot))
        d = 1.0 - dot / np.outer(norms, norms)
    else:
        x = _feature_matrix(dicts, binary=True)
        inter = (x @ x.T).toarray()
        sizes = np.diag(inter)
        union = sizes[:, None] + sizes[None, :] - inter
        with np.errstate(invalid="ignore", divide="ignore"):
            d = 1.0 - inter / union
        d[union == 0] = 0.0  # two empty sets (only possible for one-event traces)
    d = (d + d.T) / 2.0
    np.fill_diagonal(d, 0.0)
    np.clip(d, 0.0, None, out=d)
    return d


def measure_matrix(component_matrices, measure):
    """Agg distance = sum of its three component distances."""
    return sum(component_matrices[c] for c in COMPONENTS[measure])


def check_against_authors(measures, feats, component_matrices, n_pairs, rng):
    """Max absolute difference between vectorised and authors' pairwise distances, per component."""
    n = len(feats)
    if n < 2:
        return {c: 0.0 for c in component_matrices}, 0
    all_pairs = n * (n - 1) // 2
    if all_pairs <= n_pairs:
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    else:
        i = rng.integers(0, n, size=n_pairs)
        j = rng.integers(0, n, size=n_pairs)
        pairs = [(a, b) for a, b in zip(i, j) if a != b]
    diffs = {}
    for comp, mat in component_matrices.items():
        diffs[comp] = max(abs(measures.component_distance(comp, feats[a], feats[b]) - mat[a, b])
                          for a, b in pairs)
    return diffs, len(pairs)


def trace_matrix(variant_matrix, inverse):
    """Expand a variant-level matrix to the traces (``inverse[t]`` = variant index of trace t)."""
    return variant_matrix[np.ix_(inverse, inverse)]


def check_matrix(d, inverse):
    """Automatic checks on a trace distance matrix; raises AssertionError on failure."""
    checks = {
        "symmetric": bool(np.array_equal(d, d.T)),
        "zero_diagonal": bool(np.all(np.diag(d) == 0.0)),
        "non_negative": bool(np.all(d >= 0.0)),
        "no_nan": bool(not np.isnan(d).any()),
    }
    same = inverse[:, None] == inverse[None, :]
    checks["identical_traces_zero"] = bool(np.all(d[same] == 0.0))
    failed = [k for k, v in checks.items() if not v]
    if failed:
        raise AssertionError(f"Distance matrix checks failed: {failed}")
    return checks
