"""Figures per log (labels in French)."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

MEASURES = {"agg_c": ("Agg(C1,C2,Cg)", "#0072B2", "o"), "agg_j": ("Agg(J1,J2,Jg)", "#D55E00", "s")}
SINGLE = dict(color="0.35", linestyle="--", linewidth=1.2)


def _single(summary):
    s = summary[summary["measure"] == "single_model"]
    return s.iloc[0] if len(s) else None


def plot_log(summary, log_name, out_dir):
    """Two figures for one log: WF/WP vs k, and operator counts vs k."""
    out_dir.mkdir(parents=True, exist_ok=True)
    single = _single(summary)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharex=True)
    for ax, col, title in [(axes[0], "WF", "Fitness pondérée (WF)"), (axes[1], "WP", "Précision pondérée (WP)")]:
        for m, (label, color, marker) in MEASURES.items():
            s = summary[summary["measure"] == m].sort_values("k")
            ax.plot(s["k"], s[col], marker=marker, color=color, label=label)
        if single is not None:
            ax.axhline(single[col], label="Modèle unique", **SINGLE)
        ax.set_title(title)
        ax.set_xlabel("Nombre de clusters k")
        ax.set_ylabel(col)
        ax.grid(alpha=0.3)
    axes[0].legend(loc="best")
    fig.suptitle(f"Journal {log_name} : qualité pondérée en fonction de k")
    fig.tight_layout()
    fig.savefig(out_dir / f"{log_name}_wf_wp.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharex=True)
    for ax, col, title in [(axes[0], "ops_total", "Total des opérateurs (somme des modèles)"),
                           (axes[1], "ops_total_mean_per_cluster", "Opérateurs par modèle (moyenne)")]:
        for m, (label, color, marker) in MEASURES.items():
            s = summary[summary["measure"] == m].sort_values("k")
            ax.plot(s["k"], s[col], marker=marker, color=color, label=label)
        if single is not None:
            ax.axhline(single["ops_total"], label="Modèle unique", **SINGLE)
        ax.set_title(title)
        ax.set_xlabel("Nombre de clusters k")
        ax.set_ylabel("Nombre d'opérateurs")
        ax.grid(alpha=0.3)
    axes[0].legend(loc="best")
    fig.suptitle(f"Journal {log_name} : nombre d'opérateurs des arbres de processus")
    fig.tight_layout()
    fig.savefig(out_dir / f"{log_name}_operators.png", dpi=150)
    plt.close(fig)
