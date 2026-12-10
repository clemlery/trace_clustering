# trace-clustering

M1 practical part of the project "Trace clustering des traces d'agents IA à l'aide de mesures de similarités"
(La Rochelle Université, L3i, 2026-2027).

Pipeline: similarity measures Agg(C1,C2,Cg) and Agg(J1,J2,Jg) of Schreiber et al. (2026), distance matrix,
agglomerative hierarchical clustering, Inductive Miner per cluster (PM4Py), weighted fitness / precision and
process tree operator counts, compared to a single model discovered on the whole log.

## Installation

```bash
git clone --recurse-submodules <this repo>     # or, in an existing clone: git submodule update --init
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -e .
```

Tested with Python 3.14.10 on Linux. Exact versions used for the results: `results/environment.txt`.
The event logs are expected in `data/datasets/event-logs/` (not versioned, see `config.yaml`).

## Running

```bash
.venv/bin/python -m tcsm.run --config config.yaml                       # all logs, all stages
.venv/bin/python -m tcsm.run --config config.yaml --log mistral-large-latest
.venv/bin/python -m tcsm.run --config config.yaml --sample               # random sample of 200 traces per log
.venv/bin/python -m tcsm.run --config config.yaml --stages validate checks
.venv/bin/pytest                                                          # tests
```

Stages, in order: `env` (versions), `validate` (Table 8 of the paper), `checks` (log statistics and single model),
`distances` (matrices), `cluster` (clustering, discovery, evaluation), `plots`, `report` (markdown tables).
The entry point re-executes itself with `PYTHONHASHSEED=0`, as required by the reference method described in the
logs' README files (Inductive Miner breaks some ties in a hash-dependent order).

All parameters (paths, columns, measures, k values, linkage, sample size, seed, number of worker processes) are in
`config.yaml`. Defaults: average linkage, k in {2, 3, 4, 5, 6, 8, 10}, seed 42, Inductive Miner without noise
filtering, token-based replay fitness (`log_fitness`) and precision.

Runtime: a few minutes for the three Copilot logs. For the COG log, token-based replay precision dominates: from
10 to 48 minutes for each of the 12 case sets of more than 600 cases (62 minutes for the single model on a machine
that had to swap), about 6.1 hours of cumulated computing time for the 36 distinct clusters. The COG run was split
over two machines (see `RESULTS.md`, section 8). Results of each model are cached in `results/cache/` (one JSON
file per set of cases), so an interrupted run can be resumed.

## Follow-up experiments

The improvement ideas of the results report are run by a separate entry point, which reuses the pipeline's
functions and leaves the main results unchanged. It first recomputes the main clusterings and checks them against
`results/summary.csv`.

```bash
.venv/bin/python -m tcsm.followup --config config.yaml --experiment characterize stability   # no discovery, seconds
.venv/bin/python -m tcsm.followup --config config.yaml --experiment po linkage weights imf stability_wp \
    --log gemini-3-flash-preview --log gemini-3-pro-preview --log mistral-large-latest --n-jobs 8
.venv/bin/python -m tcsm.followup --config config.yaml --experiment linkage --log cog_agent --dry-run
```

| Experiment | What it does | Discovery |
|---|---|---|
| `characterize` | describes every cluster of the main clusterings: length, variants, end activity, activities more or less present than in the log, share of sessions with a tool failure or a parallel call (Copilot attributes, used only to describe) | no |
| `stability` | adjusted Rand index between the clustering of 50 random subsamples of 80 % of the cases and the full clustering | no |
| `po` | measures of the authors' `Evaluation_PO` notebook (parallelism detected by `checkPara`) | yes |
| `linkage` | `complete` and `single` linkage (`followup.linkages`, or `--linkages`) | yes |
| `weights` | aggregations with weight 1 on one or two components and 0 on the others (`followup.weights`) | yes |
| `imf` | main clusterings evaluated with Inductive Miner infrequent, noise threshold 0.2 (own cache sub-directory) | yes |
| `stability_wp` | WP of both measures and of the single model on 20 random subsamples of 80 % of the cases | yes |

`--dry-run` prints the number and sizes of the case sets that discovery would compute. Outputs are in
`results/followup/` (`summary_<experiment>.csv`, `clusters_<experiment>.csv`, `sizes_<experiment>.csv`,
`characterization.csv`, `stability_*.csv`, `po_*.csv`). These experiments go beyond the scope of the main
mission (other linkages, other weights, noise threshold, non control-flow attributes for description) and were
run at the student's request.

## Resuming the COG run on another machine

Model results are cached in `results/cache/<log>/` (one JSON file per set of cases, independent of the machine),
and `results/cache/`, `results/matrices/` and `data/` are not versioned. To continue on another machine:

1. Clone the repository with its submodule, create the virtual environment (same Python 3.14 and pinned
   requirements, so that Inductive Miner breaks ties the same way with `PYTHONHASHSEED=0`).
2. Copy `data/` and `results/cache/cog_agent/` from the first machine (same relative paths).
3. Recompute the matrices (about 30 s, deterministic), then resume; cached sets are skipped:

```bash
.venv/bin/python -m tcsm.run --stages distances --log cog_agent
.venv/bin/python -m tcsm.run --stages cluster plots report --log cog_agent --n-jobs 3
```

Each worker needs up to about 3 GB for the largest COG clusters: choose `--n-jobs` from the free memory (3 workers
on a 16 GB machine). For a long run, start the command detached from the terminal (`setsid nohup ... &`) and
redirect its output to `results/logs/` (not versioned).

## Authors' code

The measures come from https://github.com/promilab/InfoSysTraceSim, included as a git submodule in
`third_party/InfoSysTraceSim` at commit `29b46510e2ba0dfa0450440afbe4703c79feb932`.
The code is only published as notebooks; `src/tcsm/similarity.py` extracts the function and class definitions
from the notebook selected in `config.yaml` (`authors_code.variant`) and executes them unchanged:

- `formal_comparison` (default): `Notebooks/FormalComparison.ipynb`, which reproduces Table 8 of the paper;
- `evaluation_po`: `Notebooks/Evaluation_PO.ipynb`, which adds parallelism features and does not reproduce
  Table 8 (see `results/table8_validation.csv`).

Features are computed once per trace variant with the authors' code; the pairwise cosine and Jaccard distances are
vectorised and checked against the authors' pairwise functions on random pairs (`results/distances_report.csv`).

## Layout

```
config.yaml               parameters
src/tcsm/                 config, data_loading, similarity, distances, clustering, discovery, evaluation, plots,
                          report, run (entry point), followup (follow-up experiments)
tests/                    Table 8, distance matrix properties, WF / WP on a toy example
third_party/              authors' code (submodule)
results/                  outputs (see below)
RESULTS.md                factual summary of the results (in French)
```

## Results

- `results/summary.csv`: one row per (log, measure, k) and one `single_model` row per log
- `results/clusters.csv`: one row per cluster (size, fitness, precision, operator counts)
- `results/log_checks.csv`, `results/log_stats.csv`: log statistics compared with the kickoff slides
- `results/table8_validation.csv`, `results/distances_report.csv`, `results/environment.txt`
- `results/figures/`: WF / WP and operator counts as a function of k, per log
- `results/tables.md`: markdown tables generated from the CSV files
- `results/sample/`: distance matrix timing run on the 200-trace sample
- `results/matrices/` (not versioned): distance matrices `.npy` and the order of case ids
- `results/followup/`: outputs of the follow-up experiments (see above)
