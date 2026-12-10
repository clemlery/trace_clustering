"""Event log loading and descriptive statistics (control flow only)."""

import numpy as np
import pandas as pd
import pm4py

from tcsm.config import resolve

CASE, ACT, TS = "case:concept:name", "concept:name", "time:timestamp"


def load_log(cfg, name):
    """Load one CSV log, order events inside each case and convert it to the PM4Py format.

    Events are sorted (stable sort) by case, timestamp and, when the log has
    one, the recorded position column (``order_col``, ``event_index`` for the
    Copilot logs, whose parallel calls share the same timestamp).
    Only case, activity and timestamp are kept.
    """
    lc = cfg["logs"][name]
    df = pd.read_csv(resolve(cfg, lc["path"]))
    df[lc["timestamp_col"]] = pd.to_datetime(df[lc["timestamp_col"]])
    keys = [lc["case_col"], lc["timestamp_col"]]
    if lc.get("order_col"):
        keys.append(lc["order_col"])
    df = df.sort_values(keys, kind="mergesort").reset_index(drop=True)
    df = df[[lc["case_col"], lc["activity_col"], lc["timestamp_col"]]].copy()
    df[lc["case_col"]] = df[lc["case_col"]].astype(str)
    log = pm4py.format_dataframe(df, case_id=lc["case_col"], activity_key=lc["activity_col"],
                                 timestamp_key=lc["timestamp_col"])
    return log


def traces_of(log):
    """Return (case_ids, traces): traces are tuples of activities in log order."""
    grouped = log.groupby(CASE, sort=False)[ACT].apply(tuple)
    return list(grouped.index), list(grouped.values)


def log_statistics(log):
    """Descriptive statistics of a log (control flow)."""
    case_ids, traces = traces_of(log)
    lengths = np.array([len(t) for t in traces])
    n_var = len(set(traces))
    return {
        "cases": len(case_ids),
        "events": int(lengths.sum()),
        "activities": int(log[ACT].nunique()),
        "variants": n_var,
        "variants_per_case": n_var / len(case_ids),
        "len_min": int(lengths.min()),
        "len_median": float(np.median(lengths)),
        "len_max": int(lengths.max()),
    }


def sublog(log, case_ids):
    """Sub-log restricted to the given cases."""
    return log[log[CASE].isin(set(case_ids))]
