"""Markdown tables generated from the CSV files of results/ (used to write RESULTS.md)."""

import pandas as pd

MEASURE_LABELS = {"agg_c": "Agg(C1,C2,Cg)", "agg_j": "Agg(J1,J2,Jg)", "single_model": "Modèle unique"}


def _fmt(v, nd=3):
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def md_table(df, nd=3):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(_fmt(r[c], nd) for c in cols) + " |")
    return "\n".join(lines)


def per_log_table(summary, log):
    s = summary[summary["log"] == log].copy()
    s["mesure"] = s["measure"].map(MEASURE_LABELS)
    s["cluster_sizes"] = s["cluster_sizes"].astype(str).str.replace("|", "/")
    s = s.sort_values(["measure", "k"], key=lambda c: c.map({"single_model": 0, "agg_c": 1, "agg_j": 2})
                      if c.name == "measure" else c)
    cols = {"mesure": "mesure", "k": "k", "n_clusters": "clusters", "WF": "WF", "WP": "WP",
            "n_singletons": "singletons", "share_small_clusters": "part cas clusters <= 2",
            "ops_loop": "boucle", "ops_xor": "xor", "ops_parallel": "parallèle", "ops_sequence": "séquence",
            "ops_other": "autre", "ops_total": "total ops", "ops_total_mean_per_cluster": "ops / modèle",
            "cluster_sizes": "tailles"}
    return md_table(s[list(cols)].rename(columns=cols))


def comparison_table(summary, log):
    """Per k: WP and WF of both measures, differences with the single model, best WP."""
    s = summary[summary["log"] == log]
    single = s[s["measure"] == "single_model"].iloc[0]
    rows = []
    for k in sorted(s.loc[s["measure"] != "single_model", "k"].unique()):
        c = s[(s["measure"] == "agg_c") & (s["k"] == k)].iloc[0]
        j = s[(s["measure"] == "agg_j") & (s["k"] == k)].iloc[0]
        best = "Agg(C)" if c["WP"] > j["WP"] else ("Agg(J)" if j["WP"] > c["WP"] else "égalité")
        rows.append({"k": int(k), "WP Agg(C)": c["WP"], "WP Agg(J)": j["WP"],
                     "WP Agg(C) - unique": c["WP"] - single["WP"], "WP Agg(J) - unique": j["WP"] - single["WP"],
                     "WF Agg(C) - unique": c["WF"] - single["WF"], "WF Agg(J) - unique": j["WF"] - single["WF"],
                     "WP max": best})
    return md_table(pd.DataFrame(rows))


def overall_table(summary):
    """Over all k: mean WP/WF, number of k where each measure has the higher WP, k with WP > single."""
    rows = []
    for log in summary["log"].unique():
        s = summary[summary["log"] == log]
        single = s[s["measure"] == "single_model"].iloc[0]
        c = s[s["measure"] == "agg_c"].set_index("k")
        j = s[s["measure"] == "agg_j"].set_index("k")
        ks = sorted(set(c.index) & set(j.index))
        for m, t in [("agg_c", c), ("agg_j", j)]:
            other = j if m == "agg_c" else c
            rows.append({"journal": log, "mesure": MEASURE_LABELS[m],
                         "WP moyenne (k)": t.loc[ks, "WP"].mean(), "WF moyenne (k)": t.loc[ks, "WF"].mean(),
                         "WP min": t.loc[ks, "WP"].min(), "WP max": t.loc[ks, "WP"].max(),
                         "nb k avec WP > autre mesure": int((t.loc[ks, "WP"] > other.loc[ks, "WP"]).sum()),
                         "nb k avec WP > unique": int((t.loc[ks, "WP"] > single["WP"]).sum()),
                         "nb k": len(ks),
                         "WF min": t.loc[ks, "WF"].min(),
                         "ops / modèle moyen (k)": t.loc[ks, "ops_total_mean_per_cluster"].mean(),
                         "ops modèle unique": int(single["ops_total"]),
                         "nb k avec ops / modèle < unique":
                             int((t.loc[ks, "ops_total_mean_per_cluster"] < single["ops_total"]).sum()),
                         "nb k avec total ops > unique": int((t.loc[ks, "ops_total"] > single["ops_total"]).sum())})
    return md_table(pd.DataFrame(rows))


def write_tables(results_dir):
    summary = pd.read_csv(results_dir / "summary.csv")
    parts = []
    stats = pd.read_csv(results_dir / "log_stats.csv")
    parts.append("## Statistiques des journaux\n\n" + md_table(stats))
    checks = pd.read_csv(results_dir / "log_checks.csv")
    parts.append("## Écarts avec le tableau du diaporama\n\n" + md_table(checks[~checks["match"]])
                 if (~checks["match"]).any() else "## Écarts avec le tableau du diaporama\n\nAucun.")
    t8 = pd.read_csv(results_dir / "table8_validation.csv")
    parts.append("## Validation du tableau 8\n\n" + md_table(t8))
    dist = pd.read_csv(results_dir / "distances_report.csv")
    parts.append("## Matrices de distances\n\n" + md_table(dist, nd=4))
    for log in summary["log"].unique():
        parts.append(f"## {log}\n\n" + per_log_table(summary, log) + "\n\n" + comparison_table(summary, log))
    parts.append("## Synthèse sur l'ensemble des k\n\n" + overall_table(summary))
    (results_dir / "tables.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
