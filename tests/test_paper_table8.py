"""Reproduction of Table 8 of Schreiber et al. (2026) with the authors' code.

Traces of Fig. 3, as defined in cell 1 of Notebooks/FormalComparison.ipynb:
sigma0 = ABCD, sigma3 = CDAB, sigma4 = AXYD, sigma5 = CADB,
sigma6 = ABBCCD, sigma7 = ABCDAD, sigma8 = ABDACD.
"""

import pytest

from tcsm.config import REPO_ROOT
from tcsm.similarity import AuthorsMeasures

TRACES = ["ABCD", "CDAB", "AXYD", "CADB", "ABBCCD", "ABCDAD", "ABDACD"]

TABLE8 = {
    "agg_c": [0.600, 1.100, 1.000, 0.759, 0.629, 0.798],
    "agg_j": [0.750, 1.417, 1.000, 0.952, 0.952, 1.167],
}

REPO = REPO_ROOT / "third_party" / "InfoSysTraceSim"


@pytest.fixture(scope="module")
def features():
    measures = AuthorsMeasures(REPO, "formal_comparison")
    ctx = measures.log_context(TRACES)
    codes = {a: i + 1 for i, a in enumerate(sorted(set("".join(TRACES))))}
    return measures, [measures.features(t, ctx, codes) for t in TRACES]


@pytest.mark.parametrize("measure", ["agg_c", "agg_j"])
@pytest.mark.parametrize("j", range(6))
def test_table8(features, measure, j):
    measures, feats = features
    value = measures.pair_distance(measure, feats[0], feats[j + 1])
    assert value == pytest.approx(TABLE8[measure][j], abs=1e-3)


def test_identical_traces_have_zero_distance(features):
    measures, feats = features
    for f in feats:
        for m in TABLE8:
            assert measures.pair_distance(m, f, f) == pytest.approx(0.0, abs=1e-12)
