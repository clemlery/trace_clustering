"""Wrapper around the authors' implementation of the similarity measures.

The code of Schreiber et al. (2026) is only published as Jupyter notebooks
(https://github.com/promilab/InfoSysTraceSim). This module does NOT reimplement
the measures: it parses the notebook, extracts the function and class
definitions verbatim (via the ``ast`` module, without executing the data
loading or evaluation cells) and executes them in a dedicated namespace.

Two notebook versions exist and are selectable:

* ``formal_comparison`` (Notebooks/FormalComparison.ipynb): the notebook that
  produces Table 8 of the paper. Graph features: edge types (back, forward,
  cross) with their length. No parallelism.
* ``evaluation_po`` (Notebooks/Evaluation_PO.ipynb, identical code in
  Evaluation_Wabo.ipynb): the notebook used for the real-life logs. Adds
  parallelism detection (``checkPara``), which depends on the set of 2-grams
  and 3-grams of the whole log, and parallel-set features.

The per-trace feature pipelines below reproduce the data flow of the
corresponding notebook cells (cell numbers given in comments).

Convention: every function returns DISTANCES (0 = identical traces).
``cosineDist`` returns ``scipy.spatial.distance.cosine`` = 1 - cosine
similarity and ``jaccard_similarity`` returns 1 - |A n B| / |A u B|, despite
its name. Agg(C1,C2,Cg) and Agg(J1,J2,Jg) are plain sums and lie in [0, 3].
"""

import ast
import copy
import json
import string
import warnings
from collections import Counter, OrderedDict, defaultdict, deque
from pathlib import Path

import numpy as np
from scipy.spatial import distance as scipy_distance

NOTEBOOKS = {
    "formal_comparison": "Notebooks/FormalComparison.ipynb",
    "evaluation_po": "Notebooks/Evaluation_PO.ipynb",
}

COMMON_FUNCTIONS = [
    "createVector", "alignArrays", "cosineDist", "df_list", "df_list2",
    "jaccard_similarity", "intEncoder", "tuple_list", "adj_list", "bfs_4",
    "reverse_graph", "bfs_5", "common_ancestors", "Graph1", "Graph2",
    "transform_list_of_pairs", "count_entries",
]
PARALLEL_FUNCTIONS = ["join_and_replace", "checkPara", "para_features", "para_features2"]

COMPONENTS = {"agg_c": ("C1", "C2", "Cg"), "agg_j": ("J1", "J2", "Jg")}


def load_author_functions(repo_dir, variant):
    """Extract and execute the authors' definitions from the selected notebook.

    Returns a dict name -> function/class. The namespace provides the modules
    imported by the notebook (numpy as np, copy, deque, defaultdict, Counter,
    OrderedDict, and ``distance`` = scipy.spatial.distance as in the notebook
    cell that defines ``cosineDist``).
    """
    nb_path = Path(repo_dir) / NOTEBOOKS[variant]
    wanted = set(COMMON_FUNCTIONS)
    if variant == "evaluation_po":
        wanted |= set(PARALLEL_FUNCTIONS)
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    nodes = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        for cell in nb["cells"]:
            if cell["cell_type"] != "code":
                continue
            tree = ast.parse("".join(cell["source"]))
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in wanted:
                    nodes[node.name] = node  # notebook order: last definition wins
    missing = wanted - set(nodes)
    if missing:
        raise RuntimeError(f"Definitions not found in {nb_path}: {sorted(missing)}")
    namespace = {
        "np": np, "copy": copy, "deque": deque, "defaultdict": defaultdict,
        "Counter": Counter, "OrderedDict": OrderedDict, "distance": scipy_distance,
    }
    module = ast.Module(body=list(nodes.values()), type_ignores=[])
    exec(compile(module, str(nb_path), "exec"), namespace)
    return {name: namespace[name] for name in wanted}


def encode_activities(activities):
    """Map activity labels to single characters.

    The authors' code builds n-grams with ``''.join`` and marks trace start and
    end with '*' and '$'; the real-life notebooks therefore encode activities
    as single characters (``chr``). We do the same with ASCII letters, which
    never collide with '*' or '$'.
    """
    acts = sorted(set(activities))
    alphabet = string.ascii_uppercase + string.ascii_lowercase
    if len(acts) > len(alphabet):
        raise ValueError(f"Too many activities ({len(acts)}) for the single-character encoding")
    return {a: alphabet[i] for i, a in enumerate(acts)}


def _array_to_counter(arr):
    """Convert an authors' [[key, count], ...] array into a {key: int} dict."""
    return {str(k): int(v) for k, v in arr}


class AuthorsMeasures:
    """Feature extraction (authors' code) for one log, and pairwise distances."""

    def __init__(self, repo_dir, variant="formal_comparison"):
        self.variant = variant
        self.fn = load_author_functions(repo_dir, variant)

    # ------------------------------------------------------------------ features
    def log_context(self, traces):
        """Log-level information needed by the variant (parallelism sets for evaluation_po).

        Mirrors cells 75-76 of Evaluation_PO.ipynb: the set of all 2-grams
        (``df_relations``) and 3-grams (``gram_relations``) of the log.
        """
        if self.variant != "evaluation_po":
            return None
        df_set, gram_set = set(), set()
        for t in traces:
            df_set.update(self.fn["df_list"](list(t)))
            gram_set.update(self.fn["df_list2"](list(t)))
        return {"df_relations": df_set, "gram_relations": gram_set}

    def features(self, trace, context=None, global_codes=None):
        """Compute the six feature representations of one trace.

        ``trace`` is a sequence of single-character activity symbols.
        Returns a dict with count dicts for C1, C2, Cg and sets for J1, J2, Jg,
        plus the raw objects expected by the authors' pairwise functions.
        """
        f = self.fn
        char_list = list(trace)
        df = f["df_list"](char_list)
        one_gram = f["createVector"](tuple(char_list))
        two_gram = f["createVector"](df)
        if self.variant == "formal_comparison":
            # cells 35-36: global integer mapping; cell 42: indexList from intList
            if global_codes is None:
                global_codes = {a: i + 1 for i, a in enumerate(sorted(set(char_list)))}
            int_list = [global_codes[a] for a in char_list]
            index_list = list(OrderedDict.fromkeys(int_list))
            # cells 47-48: local encoding, tuple list, adjacency list
            adj = f["adj_list"](f["tuple_list"](f["intEncoder"](char_list)))
            # cell 49: Cg features
            g1 = f["Graph1"](adj, index_list).dfs()
            cg = f["count_entries"](f["transform_list_of_pairs"](g1))
            # cell 55: Jg features
            jg = f["Graph2"](adj, index_list).dfs()
        else:
            # cell 78: parallelism detection with the log-level sets
            para_list = f["checkPara"](char_list, context["df_relations"], context["gram_relations"])
            # cell 80: encoding, tuple list, adjacency list on paraList
            adj = f["adj_list"](f["tuple_list"](f["intEncoder"](para_list)))
            # cell 83
            index_list = list(OrderedDict.fromkeys(para_list))
            # cells 86 and 89: Graph1 then parallel features. As in the notebook,
            # Graph1 runs first on the same adjacency list that Graph2 uses next
            # (common_ancestors modifies the list in place in this version).
            g1 = f["Graph1"](adj, index_list).dfs()
            g5 = np.array(g1 + f["para_features"](para_list))
            cg = f["count_entries"](f["transform_list_of_pairs"](g5))
            # cells 99 and 101
            jg = f["Graph2"](adj, index_list).dfs() + f["para_features2"](para_list)
        return {
            "raw": {"C1": one_gram, "C2": two_gram, "Cg": cg,
                    "J1": char_list, "J2": df, "Jg": jg},
            "C1": _array_to_counter(one_gram),
            "C2": _array_to_counter(two_gram),
            "Cg": _array_to_counter(cg),
            "J1": set(char_list),
            "J2": set(df),
            "Jg": set(jg),
        }

    # ----------------------------------------------------------- pairwise (authors)
    def component_distance(self, comp, feat_a, feat_b):
        """Distance for one component, computed with the authors' pairwise function."""
        a, b = feat_a["raw"][comp], feat_b["raw"][comp]
        if comp.startswith("C"):
            return float(self.fn["cosineDist"](a, b))
        return float(self.fn["jaccard_similarity"](a, b))

    def pair_distance(self, measure, feat_a, feat_b):
        """Agg distance between two traces with the authors' pairwise functions."""
        return sum(self.component_distance(c, feat_a, feat_b) for c in COMPONENTS[measure])
