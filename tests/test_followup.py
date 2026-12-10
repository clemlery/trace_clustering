"""Helpers of the follow-up experiments."""

import numpy as np
import pandas as pd

from tcsm.followup import characteristic, subsamples


def test_characteristic_orders_by_absolute_difference():
    cl = pd.Series({"A": 1.0, "B": 0.5, "C": 0.1, "D": 0.0})
    log = pd.Series({"A": 0.2, "B": 0.4, "C": 0.6, "D": 0.1})
    diff = cl - log
    assert characteristic(diff, cl, log, top=2, positive=True) == "A:1.00/0.20; B:0.50/0.40"
    assert characteristic(diff, cl, log, top=2, positive=False) == "C:0.10/0.60; D:0.00/0.10"


def test_subsamples_are_seeded_sorted_and_without_replacement():
    cfg = {"seed": 42}
    spec = {"repeats": 3, "fraction": 0.8}
    a, b = subsamples(cfg, 10, spec), subsamples(cfg, 10, spec)
    assert len(a) == 3
    for x, y in zip(a, b):
        assert np.array_equal(x, y)
        assert len(x) == 8 and len(set(x)) == 8 and np.all(np.diff(x) > 0)
