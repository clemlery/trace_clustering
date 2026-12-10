"""Properties of the distance matrices built from the authors' features."""

import numpy as np
import pytest

from tcsm.config import REPO_ROOT
from tcsm.distances import (check_against_authors, check_matrix, component_matrix,
                            encode_variants, measure_matrix, trace_matrix, variant_features)
from tcsm.similarity import AuthorsMeasures, encode_activities

TRACES = [
    ("start", "go", "look", "end"),
    ("start", "go", "look", "end"),          # duplicate of the first trace
    ("start", "look", "go", "go", "end"),
    ("start", "go", "take", "go", "take", "end"),
    ("start", "end"),
    ("start", "take_from", "take", "end"),   # labels that are prefixes of each other
    ("start", "take", "take_from", "end"),
]


@pytest.fixture(scope="module")
def setup():
    measures = AuthorsMeasures(REPO_ROOT / "third_party" / "InfoSysTraceSim", "formal_comparison")
    variants = sorted(set(TRACES))
    inverse = np.array([variants.index(t) for t in TRACES])
    encoding = encode_activities({a for t in TRACES for a in t})
    feats = variant_features(measures, encode_variants(variants, encoding))
    cmats = {c: component_matrix(feats, c) for c in ["C1", "C2", "Cg", "J1", "J2", "Jg"]}
    return measures, feats, cmats, inverse


@pytest.mark.parametrize("measure", ["agg_c", "agg_j"])
def test_matrix_properties(setup, measure):
    _, _, cmats, inverse = setup
    d = trace_matrix(measure_matrix(cmats, measure), inverse)
    checks = check_matrix(d, inverse)
    assert all(checks.values())
    assert d[0, 1] == 0.0                     # identical traces
    assert np.all(d <= 3.0 + 1e-12)           # sum of three distances in [0, 1]
    off = d[~np.eye(len(d), dtype=bool) & (inverse[:, None] != inverse[None, :])]
    assert np.all(off > 0)                    # these distinct traces are all distinguished


def test_vectorised_equals_authors_pairwise(setup):
    measures, feats, cmats, _ = setup
    diffs, n = check_against_authors(measures, feats, cmats, 10_000, np.random.default_rng(0))
    assert n == len(feats) * (len(feats) - 1) // 2
    assert max(diffs.values()) < 1e-12


def test_encoding_is_single_character_and_avoids_markers():
    enc = encode_activities(["take", "take_from", "start", "end"])
    assert all(len(s) == 1 and s not in "*$" for s in enc.values())
    assert len(set(enc.values())) == 4


def test_check_matrix_rejects_bad_matrices():
    inverse = np.array([0, 1])
    with pytest.raises(AssertionError):
        check_matrix(np.array([[0.0, 1.0], [0.5, 0.0]]), inverse)
    with pytest.raises(AssertionError):
        check_matrix(np.array([[0.0, np.nan], [np.nan, 0.0]]), inverse)
