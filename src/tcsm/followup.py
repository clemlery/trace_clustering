"""Follow-up experiments on the improvement ideas of the results report.

python -m tcsm.followup --config config.yaml --experiment NAME [NAME ...] [--log NAME] [--n-jobs N] [--dry-run]

Experiments (outputs in results/followup/):
  characterize  description of every cluster of the main clusterings (no discovery)
  stability     adjusted Rand index between the clusterings of random subsamples and
                the full clustering (no discovery)
  po            Agg measures of the authors' Evaluation_PO notebook (parallelism), average linkage
  linkage       other linkage methods (followup.linkages) with the two Agg measures
  weights       aggregations with weight 1 on some components and 0 on the others (followup.weights)
  imf           main clusterings evaluated with Inductive Miner infrequent (followup.imf_noise_threshold)
  stability_wp  WP of both measures and of the single model on random subsamples

``--dry-run`` lists the case sets that discovery would compute, without computing them.
Discovery uses the cache of the main pipeline (results/cache/<log>/, keyed by the set of
cases), except imf, which has its own sub-directory. The main clusterings are recomputed
from the authors' features and checked against results/summary.csv before use.
"""

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

os.environ.setdefault("PM4PY_SHOW_PROGRESS_BAR", "False")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from tcsm.config import load_config, resolve  # noqa: E402

EXPERIMENTS = ["characterize", "stability", "po", "linkage", "weights", "imf", "stability_wp"]
MAIN_MEASURES = ["agg_c", "agg_j"]
ALL_COMPONENTS = ["C1", "C2", "Cg", "J1", "J2", "Jg"]


def followup_dir(cfg):
    d = resolve(cfg, cfg["results_dir"]) / "followup"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------------- matrices
def load_traces(cfg, name):
    """Log, case ids (str) and traces, in the order used by the main pipeline."""
    from tcsm.data_loading import load_log, traces_of

    log = load_log(cfg, name)
    case_ids, traces = traces_of(log)
    return log, [str(c) for c in case_ids], traces


def variant_matrices(cfg, log, traces, variant):
    """Variant-level distance matrices of the six components, with the authors' features.

    Returns (matrices, inverse, measures, encoded variants); ``inverse[t]`` is the
    variant index of trace t.
    """
    from tcsm.distances import component_matrix, encode_variants, variant_features
    from tcsm.similarity import AuthorsMeasures, encode_activities

    variants = sorted(set(traces))
    vindex = {v: i for i, v in enumerate(variants)}
    inverse = np.array([vindex[t] for t in traces])
    encoding = encode_activities(log["concept:name"].unique())
    measures = AuthorsMeasures(resolve(cfg, cfg["authors_code"]["repo_dir"]), variant)
    encoded = encode_variants(variants, encoding)
    feats = variant_features(measures, encoded)
    mats = {c: component_matrix(feats, c) for c in ALL_COMPONENTS}
    return mats, inverse, measures, encoded


def trace_distance(vmats, components, inverse):
    """Trace-level matrix of the sum of ``components`` (same summation order as the main pipeline)."""
    from tcsm.distances import check_matrix, trace_matrix

    d = trace_matrix(sum(vmats[c] for c in components), inverse)
    check_matrix(d, inverse)
    return d


def partitions_for(d, case_ids, k_values, method):
    """({k: {cluster_id: [case ids]}}, {k: labels}) for one linkage method."""
    from tcsm.clustering import clusters_from_labels, hierarchical_partitions

    labels = hierarchical_partitions(d, k_values, method)
    return {k: clusters_from_labels(case_ids, lab) for k, lab in labels.items()}, labels


def sizes_key(clusters):
    return "|".join(str(s) for s in sorted((len(m) for m in clusters.values()), reverse=True))


def check_main_reproduced(cfg, name, measure, clusters_by_k):
    """Raise if the recomputed clusterings differ from the cluster sizes of results/summary.csv."""
    summ = pd.read_csv(resolve(cfg, cfg["results_dir"]) / "summary.csv", dtype={"cluster_sizes": str})
    for k, clusters in clusters_by_k.items():
        row = summ[(summ["log"] == name) & (summ["measure"] == measure) & (summ["k"] == k)]
        if row.empty or row.iloc[0]["cluster_sizes"] != sizes_key(clusters):
            raise AssertionError(f"{name} {measure} k={k}: clustering differs from results/summary.csv")


def main_clusterings(cfg, name, vmats, inverse, case_ids):
    """{measure: ({k: clusters}, {k: labels}, d)} of the main pipeline, checked against summary.csv."""
    from tcsm.similarity import COMPONENTS

    out = {}
    for measure in MAIN_MEASURES:
        d = trace_distance(vmats, COMPONENTS[measure], inverse)
        by_k, labels = partitions_for(d, case_ids, cfg["clustering"]["k_values"], cfg["clustering"]["linkage"])
        check_main_reproduced(cfg, name, measure, by_k)
        out[measure] = (by_k, labels, d)
    return out


# -------------------------------------------------------------------- discovery
def _discover_task(sub_df, case_ids, cache_dir, noise):
    from tcsm.discovery import cached_discover_and_evaluate

    return cached_discover_and_evaluate(sub_df, case_ids, cache_dir, noise)


def evaluate(cfg, args, name, log, partitions, cache_dir, noise=0.0, single_ids=None, tag=""):
    """Discover and evaluate every cluster of ``partitions``: list of (meta, k, clusters).

    ``meta`` is a dict of identifying columns (``measure`` at least). With
    ``single_ids``, the single model on these cases is added (meta measure
    ``single_model``, k = 1). Returns (summary rows, cluster rows), or None with --dry-run.
    """
    from tcsm.data_loading import sublog
    from tcsm.discovery import OP_KEYS, cluster_key
    from tcsm.evaluation import summarize

    if single_ids is not None:
        partitions = [({"measure": "single_model"}, 1, {1: list(single_ids)})] + list(partitions)
    tasks = {}
    for _, _, clusters in partitions:
        for members in clusters.values():
            tasks[cluster_key(members)] = members
    todo = {key: m for key, m in tasks.items() if not (cache_dir / f"{key}.json").exists()}
    sizes = sorted((len(m) for m in todo.values()), reverse=True)
    print(f"[{tag}] {name}: {len(tasks)} distinct case sets, {len(todo)} to compute "
          f"(largest: {sizes[:15]})", flush=True)
    if args.dry_run:
        return None
    results = {}
    t0 = time.perf_counter()
    if todo:
        with ProcessPoolExecutor(max_workers=cfg["discovery"]["n_jobs"]) as ex:
            futs = {ex.submit(_discover_task, sublog(log, m), m, cache_dir, noise): key
                    for key, m in sorted(todo.items(), key=lambda kv: -len(kv[1]))}
            for fut in as_completed(futs):
                results[futs[fut]] = fut.result()
                if len(results) % 25 == 0 or len(results) == len(todo):
                    print(f"[{tag}] {name}: {len(results)}/{len(todo)} done "
                          f"({time.perf_counter() - t0:.0f}s elapsed)", flush=True)
    for key in tasks:
        if key not in results:
            results[key] = json.loads((cache_dir / f"{key}.json").read_text())

    def model_time(r):
        return r["time_discovery_s"] + r["time_fitness_s"] + r["time_precision_s"]

    summary_rows, cluster_rows = [], []
    for meta, k, clusters in partitions:
        crs = []
        for cid, members in clusters.items():
            r = results[cluster_key(members)]
            crs.append({"n": len(members), **r})
            cluster_rows.append({"log": name, **meta, "k": k, "cluster_id": cid, "n_i": len(members),
                                 "F_i": r["fitness"], "P_i": r["precision"],
                                 **{f"ops_{o}": r[f"ops_{o}"] for o in OP_KEYS},
                                 "ops_total": r["ops_total"], "runtime_s": model_time(r)})
        n = sum(len(m) for m in clusters.values())
        row = summarize(name, meta["measure"], k, crs, n, sum(model_time(c) for c in crs))
        summary_rows.append({"log": name, **meta, **{c: v for c, v in row.items() if c != "log"}})
    return summary_rows, cluster_rows


def write_rows(path, rows, keys):
    from tcsm.run import upsert_csv

    if rows:
        upsert_csv(path, pd.DataFrame(rows), keys)


def write_sizes(cfg, exp, name, partitions, meta_keys):
    """Cluster sizes of each clustering (no discovery needed): results/followup/sizes_<exp>.csv."""
    from tcsm.clustering import small_cluster_stats

    rows = []
    for meta, k, clusters in partitions:
        sizes = [len(m) for m in clusters.values()]
        n = sum(sizes)
        n_single, share_small = small_cluster_stats(sizes, n)
        rows.append({"log": name, **meta, "k": k, "n_clusters": len(sizes), "largest_share": max(sizes) / n,
                     "n_singletons": n_single, "share_small_clusters": share_small,
                     "cluster_sizes": sizes_key(clusters)})
    write_rows(followup_dir(cfg) / f"sizes_{exp}.csv", rows, ["log", *meta_keys, "k"])


def write_evaluation(cfg, exp, out, meta_keys):
    summary_rows, cluster_rows = out
    d = followup_dir(cfg)
    write_rows(d / f"summary_{exp}.csv", summary_rows, ["log", *meta_keys, "k"])
    write_rows(d / f"clusters_{exp}.csv", cluster_rows, ["log", *meta_keys, "k", "cluster_id"])


# ------------------------------------------------------------------ characterize
def case_flags(cfg, name):
    """{flag: set of case ids with at least one flagged event} (descriptive attributes only)."""
    lc = cfg["logs"][name]
    flags = lc.get("flags") or {}
    if not flags:
        return {}
    raw = pd.read_csv(resolve(cfg, lc["path"]))
    out = {}
    for flag, spec in flags.items():
        col = raw[spec["column"]]
        hit = col.notna() if spec.get("notna") else col.astype(str) == str(spec["equals"])
        out[flag] = set(raw.loc[hit, lc["case_col"]].astype(str))
    return out


def characteristic(diff, cl_share, log_share, top, positive):
    """'act:cluster_share/log_share' for the activities whose presence differs most from the log."""
    items = [(a, v) for a, v in diff.items() if (v > 0 if positive else v < 0)]
    items.sort(key=lambda av: (-abs(av[1]), av[0]))
    return "; ".join(f"{a}:{cl_share[a]:.2f}/{log_share[a]:.2f}" for a, _ in items[:top])


def describe_cluster(members, trace_of, presence, log_share, ends, flags, top=3):
    traces = [trace_of[c] for c in members]
    lengths = np.array([len(t) for t in traces])
    cl_share = presence.loc[members].mean()
    diff = cl_share - log_share
    counts = pd.Series([" > ".join(t) for t in traces]).value_counts()
    row = {
        "n_variants": int(len(counts)),
        "len_min": int(lengths.min()),
        "len_median": float(np.median(lengths)),
        "len_max": int(lengths.max()),
        "share_ending_with_end": float(np.mean([t[-1] in ends for t in traces])) if ends else np.nan,
        **{f"share_{f}": float(np.mean([c in s for c in members])) for f, s in flags.items()},
        "more_present": characteristic(diff, cl_share, log_share, top, True),
        "less_present": characteristic(diff, cl_share, log_share, top, False),
        "top_variant_share": float(counts.iloc[0] / len(members)),
        "top_variant": counts.index[0],
    }
    return row


def exp_characterize(cfg, args, logs):
    rows = []
    for name in logs:
        log, case_ids, traces = load_traces(cfg, name)
        vmats, inverse, _, _ = variant_matrices(cfg, log, traces, cfg["authors_code"]["variant"])
        main = main_clusterings(cfg, name, vmats, inverse, case_ids)
        trace_of = dict(zip(case_ids, traces))
        acts = sorted(log["concept:name"].unique())
        presence = pd.DataFrame([[a in set(t) for a in acts] for t in traces], index=case_ids, columns=acts)
        log_share = presence.mean()
        ends = set(cfg["logs"][name].get("end_activities") or [])
        flags = case_flags(cfg, name)
        log_row = describe_cluster(case_ids, trace_of, presence, log_share, ends, flags)
        rows.append({"log": name, "measure": "single_model", "k": 1, "cluster_id": 1,
                     "n_i": len(case_ids), "share_of_log": 1.0, **log_row})
        for measure, (by_k, _, _) in main.items():
            for k, clusters in by_k.items():
                for cid, members in clusters.items():
                    rows.append({"log": name, "measure": measure, "k": k, "cluster_id": cid,
                                 "n_i": len(members), "share_of_log": len(members) / len(case_ids),
                                 **describe_cluster(members, trace_of, presence, log_share, ends, flags)})
        print(f"[characterize] {name}: clusterings reproduced, {len(rows)} rows so far", flush=True)
    df = pd.DataFrame(rows)
    main_clusters = pd.read_csv(resolve(cfg, cfg["results_dir"]) / "clusters.csv")
    df = df.merge(main_clusters[["log", "measure", "k", "cluster_id", "n_i", "P_i", "ops_total"]],
                  on=["log", "measure", "k", "cluster_id"], how="left", suffixes=("", "_main"))
    if not (df["n_i"] == df["n_i_main"]).all():
        raise AssertionError("cluster ids differ from results/clusters.csv")
    df = df.drop(columns="n_i_main")
    write_rows(followup_dir(cfg) / "characterization.csv", df.to_dict("records"),
               ["log", "measure", "k", "cluster_id"])


# --------------------------------------------------------------------- stability
def subsamples(cfg, n, spec):
    """Seeded random subsamples (sorted indices, without replacement), identical for every measure."""
    rng = np.random.default_rng(cfg["seed"])
    m = int(round(spec["fraction"] * n))
    return [np.sort(rng.choice(n, size=m, replace=False)) for _ in range(spec["repeats"])]


def exp_stability(cfg, args, logs):
    from sklearn.metrics import adjusted_rand_score

    from tcsm.clustering import hierarchical_partitions

    spec = cfg["followup"]["stability"]
    ks = cfg["clustering"]["k_values"]
    rows = []
    for name in logs:
        log, case_ids, traces = load_traces(cfg, name)
        vmats, inverse, _, _ = variant_matrices(cfg, log, traces, cfg["authors_code"]["variant"])
        main = main_clusterings(cfg, name, vmats, inverse, case_ids)
        samples = subsamples(cfg, len(case_ids), spec)
        for measure, (_, labels, d) in main.items():
            for r, idx in enumerate(samples):
                sub = hierarchical_partitions(d[np.ix_(idx, idx)], ks, cfg["clustering"]["linkage"])
                for k in ks:
                    rows.append({"log": name, "measure": measure, "k": k, "repeat": r, "n_sub": len(idx),
                                 "n_clusters_sub": len(set(sub[k])),
                                 "ari": adjusted_rand_score(labels[k][idx], sub[k])})
        print(f"[stability] {name}: {len(samples)} subsamples of {len(samples[0])} cases", flush=True)
    runs = pd.DataFrame(rows)
    d = followup_dir(cfg)
    write_rows(d / "stability_ari_runs.csv", rows, ["log", "measure", "k", "repeat"])
    runs = pd.read_csv(d / "stability_ari_runs.csv")
    agg = runs.groupby(["log", "measure", "k"])["ari"].agg(
        repeats="count", ari_mean="mean", ari_p05=lambda s: s.quantile(0.05),
        ari_median="median", ari_p95=lambda s: s.quantile(0.95), ari_min="min").reset_index()
    agg.to_csv(d / "stability_ari.csv", index=False)


def exp_stability_wp(cfg, args, logs):
    from tcsm.similarity import COMPONENTS

    spec = cfg["followup"]["stability_wp"]
    ks = cfg["clustering"]["k_values"]
    res = resolve(cfg, cfg["results_dir"])
    for name in logs:
        log, case_ids, traces = load_traces(cfg, name)
        vmats, inverse, _, _ = variant_matrices(cfg, log, traces, cfg["authors_code"]["variant"])
        dmats = {m: trace_distance(vmats, COMPONENTS[m], inverse) for m in MAIN_MEASURES}
        partitions = []
        for r, idx in enumerate(subsamples(cfg, len(case_ids), spec)):
            sub_ids = [case_ids[i] for i in idx]
            partitions.append(({"measure": "single_model", "repeat": r}, 1, {1: sub_ids}))
            for measure, d in dmats.items():
                by_k, _ = partitions_for(d[np.ix_(idx, idx)], sub_ids, ks, cfg["clustering"]["linkage"])
                partitions += [({"measure": measure, "repeat": r}, k, c) for k, c in by_k.items()]
        out = evaluate(cfg, args, name, log, partitions, res / "cache" / name, tag="stability_wp")
        if out is not None:
            write_rows(followup_dir(cfg) / "stability_wp_runs.csv", out[0], ["log", "measure", "repeat", "k"])
    path = followup_dir(cfg) / "stability_wp_runs.csv"
    if args.dry_run or not path.exists():
        return
    runs = pd.read_csv(path)
    single = runs[runs["measure"] == "single_model"].set_index(["log", "repeat"])["WP"]
    wide = runs[runs["measure"] != "single_model"].pivot_table(index=["log", "repeat", "k"],
                                                               columns="measure", values="WP").reset_index()
    wide["single"] = [single[(lg, r)] for lg, r in zip(wide["log"], wide["repeat"])]
    wide["diff_c_minus_j"] = wide["agg_c"] - wide["agg_j"]
    rows = []
    for (lg, k), g in wide.groupby(["log", "k"]):
        rows.append({"log": lg, "k": k, "repeats": len(g),
                     "share_c_better": float((g["agg_c"] > g["agg_j"]).mean()),
                     "share_j_better": float((g["agg_j"] > g["agg_c"]).mean()),
                     "diff_median": float(g["diff_c_minus_j"].median()),
                     "diff_p05": float(g["diff_c_minus_j"].quantile(0.05)),
                     "diff_p95": float(g["diff_c_minus_j"].quantile(0.95)),
                     "share_c_above_single": float((g["agg_c"] > g["single"]).mean()),
                     "share_j_above_single": float((g["agg_j"] > g["single"]).mean()),
                     "gain_c_median": float((g["agg_c"] - g["single"]).median()),
                     "gain_j_median": float((g["agg_j"] - g["single"]).median())})
    pd.DataFrame(rows).to_csv(followup_dir(cfg) / "stability_wp.csv", index=False)


# -------------------------------------------------------------------------- po
def exp_po(cfg, args, logs):
    from sklearn.metrics import adjusted_rand_score

    from tcsm.similarity import COMPONENTS

    ks = cfg["clustering"]["k_values"]
    res = resolve(cfg, cfg["results_dir"])
    detect_rows, compare_rows = [], []
    for name in logs:
        log, case_ids, traces = load_traces(cfg, name)
        base, inverse, _, _ = variant_matrices(cfg, log, traces, cfg["authors_code"]["variant"])
        main = main_clusterings(cfg, name, base, inverse, case_ids)
        vmats, inverse_po, measures, encoded = variant_matrices(cfg, log, traces, "evaluation_po")
        assert np.array_equal(inverse, inverse_po)
        # parallel sets found by the authors' checkPara (cell 78), decoded to activity names
        ctx = measures.log_context(encoded)
        decode = {v: k for k, v in _encoding(log).items()}
        merged = [[e for e in measures.fn["checkPara"](list(v), ctx["df_relations"], ctx["gram_relations"])
                   if len(e) > 1] for v in encoded]
        has = np.array([len(x) > 0 for x in merged])
        sets = sorted({"||".join(decode[ch] for ch in e) for x in merged for e in x})
        detect_rows.append({"log": name, "variants": len(encoded), "variants_with_parallel_set": int(has.sum()),
                            "share_traces_with_parallel_set": float(has[inverse].mean()),
                            "distinct_parallel_sets": len(sets), "parallel_sets": "; ".join(sets)})
        partitions = []
        for measure in MAIN_MEASURES:
            d = trace_distance(vmats, COMPONENTS[measure], inverse)
            by_k, labels = partitions_for(d, case_ids, ks, cfg["clustering"]["linkage"])
            _, main_labels, d_main = main[measure]
            iu = np.triu_indices_from(d, k=1)
            corr = float(np.corrcoef(d[iu], d_main[iu])[0, 1])
            for k, clusters in by_k.items():
                partitions.append(({"measure": measure, "variant": "evaluation_po"}, k, clusters))
                compare_rows.append({"log": name, "measure": measure, "k": k,
                                     "pearson_distances_vs_main": corr,
                                     "share_pairs_changed": float(np.mean(d[iu] != d_main[iu])),
                                     "ari_vs_main": adjusted_rand_score(main_labels[k], labels[k]),
                                     "cluster_sizes": sizes_key(clusters)})
        out = evaluate(cfg, args, name, log, partitions, res / "cache" / name, tag="po")
        if out is not None:
            write_evaluation(cfg, "po", out, ["measure", "variant"])
    d = followup_dir(cfg)
    write_rows(d / "po_detection.csv", detect_rows, ["log"])
    write_rows(d / "po_comparison.csv", compare_rows, ["log", "measure", "k"])


def _encoding(log):
    from tcsm.similarity import encode_activities

    return encode_activities(log["concept:name"].unique())


# --------------------------------------------------------------- linkage, weights
def exp_linkage(cfg, args, logs):
    from tcsm.similarity import COMPONENTS

    ks = cfg["clustering"]["k_values"]
    res = resolve(cfg, cfg["results_dir"])
    for name in logs:
        log, case_ids, traces = load_traces(cfg, name)
        vmats, inverse, _, _ = variant_matrices(cfg, log, traces, cfg["authors_code"]["variant"])
        main_clusterings(cfg, name, vmats, inverse, case_ids)
        partitions = []
        for method in cfg["followup"]["linkages"]:
            for measure in MAIN_MEASURES:
                d = trace_distance(vmats, COMPONENTS[measure], inverse)
                by_k, _ = partitions_for(d, case_ids, ks, method)
                partitions += [({"measure": measure, "linkage": method}, k, c) for k, c in by_k.items()]
        write_sizes(cfg, "linkage", name, partitions, ["measure", "linkage"])
        out = evaluate(cfg, args, name, log, partitions, res / "cache" / name, tag="linkage")
        if out is not None:
            write_evaluation(cfg, "linkage", out, ["measure", "linkage"])


def exp_weights(cfg, args, logs):
    ks = cfg["clustering"]["k_values"]
    res = resolve(cfg, cfg["results_dir"])
    for name in logs:
        log, case_ids, traces = load_traces(cfg, name)
        vmats, inverse, _, _ = variant_matrices(cfg, log, traces, cfg["authors_code"]["variant"])
        main_clusterings(cfg, name, vmats, inverse, case_ids)
        partitions = []
        for comps in cfg["followup"]["weights"]:
            d = trace_distance(vmats, comps, inverse)
            by_k, _ = partitions_for(d, case_ids, ks, cfg["clustering"]["linkage"])
            partitions += [({"measure": "+".join(comps)}, k, c) for k, c in by_k.items()]
        write_sizes(cfg, "weights", name, partitions, ["measure"])
        out = evaluate(cfg, args, name, log, partitions, res / "cache" / name, tag="weights")
        if out is not None:
            write_evaluation(cfg, "weights", out, ["measure"])


# ----------------------------------------------------------------------------- imf
def exp_imf(cfg, args, logs):
    noise = cfg["followup"]["imf_noise_threshold"]
    res = resolve(cfg, cfg["results_dir"])
    for name in logs:
        log, case_ids, traces = load_traces(cfg, name)
        vmats, inverse, _, _ = variant_matrices(cfg, log, traces, cfg["authors_code"]["variant"])
        main = main_clusterings(cfg, name, vmats, inverse, case_ids)
        partitions = [({"measure": measure, "noise_threshold": noise}, k, c)
                      for measure, (by_k, _, _) in main.items() for k, c in by_k.items()]
        out = evaluate(cfg, args, name, log, partitions, res / "cache" / name / f"imf_{noise}",
                       noise=noise, single_ids=case_ids, tag="imf")
        if out is not None:
            for row in out[0] + out[1]:
                row.setdefault("noise_threshold", noise)
            write_evaluation(cfg, "imf", out, ["measure", "noise_threshold"])


# ---------------------------------------------------------------------------- main
def main(argv=None):
    from tcsm.run import ensure_hashseed

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--experiment", nargs="+", required=True, choices=EXPERIMENTS)
    p.add_argument("--log", action="append", help="log name (repeatable); default: all logs")
    p.add_argument("--n-jobs", type=int, default=None, help="override discovery.n_jobs")
    p.add_argument("--linkages", nargs="+", default=None, help="override followup.linkages (linkage experiment)")
    p.add_argument("--dry-run", action="store_true",
                   help="list the case sets to discover without computing them")
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    if args.n_jobs is not None:
        cfg["discovery"]["n_jobs"] = args.n_jobs
    if args.linkages is not None:
        cfg["followup"]["linkages"] = args.linkages
    ensure_hashseed(cfg, "tcsm.followup")
    logs = args.log or list(cfg["logs"])
    unknown = set(logs) - set(cfg["logs"])
    if unknown:
        p.error(f"unknown log(s): {sorted(unknown)}")
    for exp in args.experiment:
        t0 = time.perf_counter()
        globals()[f"exp_{exp}"](cfg, args, logs)
        print(f"== experiment {exp} done in {time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
