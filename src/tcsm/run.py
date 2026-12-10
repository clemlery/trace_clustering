"""Single entry point: python -m tcsm.run --config config.yaml [--log NAME] [--sample] [--stages ...]

Stages (in order): env, validate, checks, distances, cluster, plots, report.
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib import metadata

os.environ.setdefault("PM4PY_SHOW_PROGRESS_BAR", "False")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from tcsm.config import load_config, resolve  # noqa: E402

STAGES = ["env", "validate", "checks", "distances", "cluster", "plots", "report"]
PAPER_TRACES = ["ABCD", "CDAB", "AXYD", "CADB", "ABBCCD", "ABCDAD", "ABDACD"]
TABLE8 = {"agg_c": [0.600, 1.100, 1.000, 0.759, 0.629, 0.798],
          "agg_j": [0.750, 1.417, 1.000, 0.952, 0.952, 1.167]}


def ensure_hashseed(cfg, module="tcsm.run"):
    """Re-execute the interpreter with PYTHONHASHSEED set (reference method of the logs)."""
    wanted = str(cfg["discovery"]["pythonhashseed"])
    if os.environ.get("PYTHONHASHSEED") != wanted:
        env = dict(os.environ, PYTHONHASHSEED=wanted)
        os.execve(sys.executable, [sys.executable, "-m", module, *sys.argv[1:]], env)


def out_dir(cfg, sample):
    d = resolve(cfg, cfg["results_dir"])
    return d / "sample" if sample else d


def upsert_csv(path, df, keys):
    """Write ``df`` into ``path``, replacing existing rows with the same values of ``keys``."""
    if path.exists():
        old = pd.read_csv(path)
        mask = old.set_index(keys).index.isin(df.set_index(keys).index)
        df = pd.concat([old[~mask], df], ignore_index=True)
    df.to_csv(path, index=False)
    return df


# --------------------------------------------------------------------------- env
def stage_env(cfg, args):
    res = resolve(cfg, cfg["results_dir"])
    res.mkdir(parents=True, exist_ok=True)
    repo = resolve(cfg, cfg["authors_code"]["repo_dir"])
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    lines = [f"python {platform.python_version()} ({platform.platform()})",
             f"PYTHONHASHSEED={os.environ.get('PYTHONHASHSEED')}",
             f"seed={cfg['seed']}",
             f"authors_code_commit={commit}",
             f"authors_code_variant={cfg['authors_code']['variant']}"]
    for pkg in ["pm4py", "numpy", "scipy", "scikit-learn", "pandas", "matplotlib", "PyYAML", "pytest"]:
        lines.append(f"{pkg}=={metadata.version(pkg)}")
    (res / "environment.txt").write_text("\n".join(lines) + "\n")
    if commit != cfg["authors_code"]["commit"]:
        print(f"WARNING: authors' code at {commit}, config expects {cfg['authors_code']['commit']}")


# ---------------------------------------------------------------------- validate
def stage_validate(cfg, args):
    from tcsm.similarity import AuthorsMeasures

    rows = []
    codes = {a: i + 1 for i, a in enumerate(sorted(set("".join(PAPER_TRACES))))}
    for variant in ["formal_comparison", "evaluation_po"]:
        m = AuthorsMeasures(resolve(cfg, cfg["authors_code"]["repo_dir"]), variant)
        ctx = m.log_context(PAPER_TRACES)
        feats = [m.features(t, ctx, codes) for t in PAPER_TRACES]
        for measure, expected in TABLE8.items():
            for j, exp in enumerate(expected):
                val = m.pair_distance(measure, feats[0], feats[j + 1])
                rows.append({"variant": variant, "measure": measure, "pair": f"s(sigma0,sigma{j + 3})",
                             "paper": exp, "computed": round(val, 6), "abs_diff": round(abs(val - exp), 6),
                             "match_1e-3": abs(val - exp) <= 1e-3})
    df = pd.DataFrame(rows)
    df.to_csv(resolve(cfg, cfg["results_dir"]) / "table8_validation.csv", index=False)
    for variant, g in df.groupby("variant"):
        print(f"Table 8 [{variant}]: {int(g['match_1e-3'].sum())}/{len(g)} values match")


# ------------------------------------------------------------------------ checks
def stage_checks(cfg, args, logs):
    from tcsm.data_loading import load_log, log_statistics, traces_of
    from tcsm.discovery import cached_discover_and_evaluate

    res = resolve(cfg, cfg["results_dir"])
    rows, stats_rows = [], []
    for name in logs:
        log = load_log(cfg, name)
        st = log_statistics(log)
        case_ids, _ = traces_of(log)
        t0 = time.perf_counter()
        model = cached_discover_and_evaluate(log, case_ids, res / "cache" / name)
        print(f"[checks] {name}: single model in {time.perf_counter() - t0:.1f}s "
              f"(F={model['fitness']:.4f}, P={model['precision']:.4f})")
        st.update({"fitness": model["fitness"], "precision": model["precision"]})
        stats_rows.append({"log": name, **st, **{k: v for k, v in model.items() if k.startswith("ops_")}})
        for metric, exp in cfg["logs"][name]["expected"].items():
            obs = st[metric]
            if metric in ("fitness", "precision"):
                match = round(obs, 2) == round(exp, 2)
                note = "observed rounded to 2 decimals"
            else:
                match = obs == exp
                note = ""
            rows.append({"log": name, "metric": metric, "expected_kickoff": exp,
                         "observed": obs, "match": match, "note": note})
    upsert_csv(res / "log_checks.csv", pd.DataFrame(rows), ["log", "metric"])
    upsert_csv(res / "log_stats.csv", pd.DataFrame(stats_rows), ["log"])
    bad = [r for r in rows if not r["match"]]
    for r in bad:
        print(f"[checks] DISCREPANCY {r['log']} {r['metric']}: expected {r['expected_kickoff']}, "
              f"observed {r['observed']}")


# --------------------------------------------------------------------- distances
def select_cases(cfg, case_ids, traces, sample):
    """All cases, or a seeded random sample of ``sample.size`` cases."""
    n = cfg["sample"]["size"]
    if not sample or len(case_ids) <= n:
        return case_ids, traces
    rng = np.random.default_rng(cfg["seed"])
    idx = np.sort(rng.choice(len(case_ids), size=n, replace=False))
    return [case_ids[i] for i in idx], [traces[i] for i in idx]


def stage_distances(cfg, args, logs):
    from tcsm.data_loading import load_log, traces_of
    from tcsm.distances import (check_against_authors, check_matrix, component_matrix,
                                encode_variants, measure_matrix, trace_matrix, variant_features)
    from tcsm.similarity import COMPONENTS, AuthorsMeasures, encode_activities

    out = out_dir(cfg, args.sample)
    mdir = resolve(cfg, cfg["matrices_dir"]) / ("sample" if args.sample else "full")
    mdir.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    measures = AuthorsMeasures(resolve(cfg, cfg["authors_code"]["repo_dir"]), cfg["authors_code"]["variant"])
    rows = []
    for name in logs:
        log = load_log(cfg, name)
        case_ids, traces = select_cases(cfg, *traces_of(log), args.sample)
        variants = sorted(set(traces))
        vindex = {v: i for i, v in enumerate(variants)}
        inverse = np.array([vindex[t] for t in traces])
        encoding = encode_activities(log["concept:name"].unique())
        t0 = time.perf_counter()
        feats = variant_features(measures, encode_variants(variants, encoding))
        t_feat = time.perf_counter() - t0
        comps = sorted({c for m in cfg["measures"] for c in COMPONENTS[m]})
        t0 = time.perf_counter()
        cmats = {c: component_matrix(feats, c) for c in comps}
        t_pairs = time.perf_counter() - t0
        rng = np.random.default_rng(cfg["seed"])
        t0 = time.perf_counter()
        diffs, n_checked = check_against_authors(measures, feats, cmats, cfg["distances"]["check_pairs"], rng)
        t_check = time.perf_counter() - t0
        np.save(mdir / f"{name}__case_ids.npy", np.array(case_ids))
        (mdir / f"{name}__encoding.json").write_text(json.dumps(encoding, indent=1))
        for measure in cfg["measures"]:
            d = trace_matrix(measure_matrix(cmats, measure), inverse)
            checks = check_matrix(d, inverse)
            np.save(mdir / f"{name}__{measure}.npy", d)
            off = d[np.triu_indices_from(d, k=1)]
            rows.append({"log": name, "measure": measure, "n_traces": len(traces), "n_variants": len(variants),
                         "n_pairs": len(off), "variant": cfg["authors_code"]["variant"],
                         "time_features_s": t_feat, "time_pairs_s": t_pairs,
                         "pairs_checked_vs_authors": n_checked,
                         "time_check_vs_authors_s": t_check,
                         "max_abs_diff_vs_authors": max(diffs[c] for c in COMPONENTS[measure]),
                         "dist_min_offdiag": float(off.min()) if len(off) else 0.0,
                         "dist_median": float(np.median(off)) if len(off) else 0.0,
                         "dist_max": float(off.max()) if len(off) else 0.0,
                         "share_zero_offdiag": float(np.mean(off == 0)) if len(off) else 0.0,
                         **{f"check_{k}": v for k, v in checks.items()}})
        print(f"[distances] {name}: {len(traces)} traces, {len(variants)} variants, features {t_feat:.1f}s, "
              f"pairs {t_pairs:.2f}s, check vs authors on {n_checked} pairs: max diff "
              f"{max(diffs.values()):.2e} ({t_check:.1f}s)")
    upsert_csv(out / "distances_report.csv", pd.DataFrame(rows), ["log", "measure"])


# ----------------------------------------------------------------------- cluster
def _discover_task(sub_df, case_ids, cache_dir):
    from tcsm.discovery import cached_discover_and_evaluate
    return cached_discover_and_evaluate(sub_df, case_ids, cache_dir)


def stage_cluster(cfg, args, logs):
    from tcsm.clustering import clusters_from_labels, hierarchical_partitions
    from tcsm.data_loading import load_log, sublog
    from tcsm.discovery import OP_KEYS, cluster_key
    from tcsm.evaluation import summarize

    out = out_dir(cfg, args.sample)
    res = resolve(cfg, cfg["results_dir"])
    mdir = resolve(cfg, cfg["matrices_dir"]) / ("sample" if args.sample else "full")
    summary_rows, cluster_rows = [], []
    for name in logs:
        log = load_log(cfg, name)
        cache_dir = res / "cache" / name
        case_ids = [str(c) for c in np.load(mdir / f"{name}__case_ids.npy")]
        partitions = {}
        for measure in cfg["measures"]:
            d = np.load(mdir / f"{name}__{measure}.npy")
            t0 = time.perf_counter()
            parts = hierarchical_partitions(d, cfg["clustering"]["k_values"], cfg["clustering"]["linkage"])
            t_clu = time.perf_counter() - t0
            for k, labels in parts.items():
                partitions[(measure, k)] = (clusters_from_labels(case_ids, labels), t_clu)
                n_found = len(set(labels))
                if n_found != k:
                    print(f"[cluster] NOTE {name} {measure} k={k}: fcluster returned {n_found} clusters")
        # unique case sets to evaluate (single model first)
        tasks = {cluster_key(case_ids): case_ids}
        for clusters, _ in partitions.values():
            for members in clusters.values():
                tasks[cluster_key(members)] = members
        todo = {key: m for key, m in tasks.items() if not (cache_dir / f"{key}.json").exists()}
        if args.max_size is not None:
            # compute-only mode: fill the cache with the small case sets (smallest first), no summary
            todo = {key: m for key, m in todo.items() if len(m) <= args.max_size}
        print(f"[cluster] {name}: {len(tasks)} distinct case sets, {len(todo)} to compute "
              f"(sizes: {sorted((len(m) for m in todo.values()), reverse=True)[:12]}...)")
        results = {}
        t0 = time.perf_counter()
        order = 1 if args.max_size is not None else -1
        with ProcessPoolExecutor(max_workers=cfg["discovery"]["n_jobs"]) as ex:
            futs = {ex.submit(_discover_task, sublog(log, m), m, cache_dir): key
                    for key, m in sorted(todo.items(), key=lambda kv: order * len(kv[1]))}
            for fut in as_completed(futs):
                results[futs[fut]] = fut.result()
                print(f"[cluster] {name}: {len(results)}/{len(todo)} done "
                      f"({time.perf_counter() - t0:.0f}s elapsed)", flush=True)
        if args.max_size is not None:
            print(f"[cluster] {name}: compute-only mode (--max-size), summary not written")
            continue
        for key in tasks:
            if key not in results:
                results[key] = json.loads((cache_dir / f"{key}.json").read_text())

        def model_time(r):
            return r["time_discovery_s"] + r["time_fitness_s"] + r["time_precision_s"]

        single = results[cluster_key(case_ids)]
        n = len(case_ids)
        single_cr = [{"n": n, **single}]
        summary_rows.append(summarize(name, "single_model", 1, single_cr, n, model_time(single)))
        cluster_rows.append({"log": name, "measure": "single_model", "k": 1, "cluster_id": 1, "n_i": n,
                             "F_i": single["fitness"], "P_i": single["precision"],
                             **{f"ops_{o}": single[f"ops_{o}"] for o in OP_KEYS},
                             "ops_total": single["ops_total"], "runtime_s": model_time(single)})
        for (measure, k), (clusters, t_clu) in partitions.items():
            crs = []
            for cid, members in clusters.items():
                r = results[cluster_key(members)]
                crs.append({"n": len(members), **r})
                cluster_rows.append({"log": name, "measure": measure, "k": k, "cluster_id": cid,
                                     "n_i": len(members), "F_i": r["fitness"], "P_i": r["precision"],
                                     **{f"ops_{o}": r[f"ops_{o}"] for o in OP_KEYS},
                                     "ops_total": r["ops_total"], "runtime_s": model_time(r)})
            runtime = t_clu + sum(model_time(c) for c in crs)
            summary_rows.append(summarize(name, measure, k, crs, n, runtime))
    if not summary_rows:
        return
    out.mkdir(parents=True, exist_ok=True)
    upsert_csv(out / "summary.csv", pd.DataFrame(summary_rows), ["log", "measure", "k"])
    upsert_csv(out / "clusters.csv", pd.DataFrame(cluster_rows), ["log", "measure", "k", "cluster_id"])


# ------------------------------------------------------------------------- plots
def stage_plots(cfg, args, logs):
    from tcsm.plots import plot_log

    out = out_dir(cfg, args.sample)
    summary = pd.read_csv(out / "summary.csv")
    for name in logs:
        if name in set(summary["log"]):
            plot_log(summary[summary["log"] == name], name, out / "figures")


def stage_report(cfg, args):
    from tcsm.report import write_tables

    write_tables(out_dir(cfg, args.sample))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--log", action="append", help="log name (repeatable); default: all logs")
    p.add_argument("--sample", action="store_true", help="use a random sample of traces (sample.size)")
    p.add_argument("--stages", nargs="+", choices=STAGES, default=STAGES)
    p.add_argument("--n-jobs", type=int, default=None,
                   help="override discovery.n_jobs (worker processes; about 2.5 GB each for the large COG clusters)")
    p.add_argument("--max-size", type=int, default=None,
                   help="cluster stage only: compute (and cache) only case sets of at most this size, "
                        "smallest first, without writing the summary (to run beside a full run)")
    args = p.parse_args(argv)
    cfg = load_config(args.config)
    if args.n_jobs is not None:
        cfg["discovery"]["n_jobs"] = args.n_jobs
    ensure_hashseed(cfg)
    logs = args.log or list(cfg["logs"])
    unknown = set(logs) - set(cfg["logs"])
    if unknown:
        p.error(f"unknown log(s): {sorted(unknown)}")
    resolve(cfg, cfg["results_dir"]).mkdir(parents=True, exist_ok=True)
    for stage in STAGES:
        if stage not in args.stages:
            continue
        t0 = time.perf_counter()
        if stage in ("env", "validate", "report"):
            globals()[f"stage_{stage}"](cfg, args)
        else:
            globals()[f"stage_{stage}"](cfg, args, logs)
        print(f"== stage {stage} done in {time.perf_counter() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
