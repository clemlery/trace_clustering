"""Process discovery (Inductive Miner, default settings) and model evaluation."""

import hashlib
import json
import time
from collections import Counter

import pm4py
from pm4py.objects.process_tree.obj import Operator

OPERATOR_NAMES = {
    Operator.LOOP: "loop",
    Operator.XOR: "xor",
    Operator.PARALLEL: "parallel",
    Operator.SEQUENCE: "sequence",
}
OP_KEYS = ["loop", "xor", "parallel", "sequence", "other"]


def count_operators(tree):
    """Count the operator nodes of a process tree (leaves, including tau, are not counted)."""
    counts = Counter({k: 0 for k in OP_KEYS})
    stack = [tree]
    while stack:
        node = stack.pop()
        if node.operator is not None:
            counts[OPERATOR_NAMES.get(node.operator, "other")] += 1
        stack.extend(node.children)
    return dict(counts)


def discover_and_evaluate(log, noise_threshold=0.0):
    """Inductive Miner (no noise filtering by default) on ``log``, then token-based replay on the same log.

    The process tree is discovered with ``pm4py.discover_process_tree_inductive``
    and converted to a Petri net; this is the conversion that
    ``pm4py.discover_petri_net_inductive`` performs internally. A positive
    ``noise_threshold`` gives Inductive Miner infrequent (follow-up experiment
    only; the main pipeline always uses the default 0).
    """
    t0 = time.perf_counter()
    if noise_threshold:
        tree = pm4py.discover_process_tree_inductive(log, noise_threshold=noise_threshold)
    else:
        tree = pm4py.discover_process_tree_inductive(log)
    net, im, fm = pm4py.convert_to_petri_net(tree)
    t1 = time.perf_counter()
    fitness = pm4py.fitness_token_based_replay(log, net, im, fm)["log_fitness"]
    t2 = time.perf_counter()
    precision = pm4py.precision_token_based_replay(log, net, im, fm)
    t3 = time.perf_counter()
    ops = count_operators(tree)
    return {
        "fitness": float(fitness),
        "precision": float(precision),
        **{f"ops_{k}": v for k, v in ops.items()},
        "ops_total": sum(ops.values()),
        "tree": str(tree),
        "time_discovery_s": t1 - t0,
        "time_fitness_s": t2 - t1,
        "time_precision_s": t3 - t2,
    }


def cluster_key(case_ids):
    """Stable key of a set of cases (used to cache cluster results)."""
    h = hashlib.sha1("\n".join(sorted(case_ids)).encode()).hexdigest()
    return f"{len(case_ids)}_{h[:16]}"


def cached_discover_and_evaluate(log, case_ids, cache_dir, noise_threshold=0.0):
    """Same as ``discover_and_evaluate`` on the sub-log of ``case_ids``, cached on disk.

    Hierarchical clusterings are nested: many clusters are shared between
    values of k, and between runs. The cache file name depends only on the
    set of cases, so ``cache_dir`` must be specific to the miner settings.
    """
    from tcsm.data_loading import sublog

    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / f"{cluster_key(case_ids)}.json"
    if path.exists():
        return json.loads(path.read_text())
    res = discover_and_evaluate(sublog(log, case_ids), noise_threshold)
    path.write_text(json.dumps(res))
    return res
