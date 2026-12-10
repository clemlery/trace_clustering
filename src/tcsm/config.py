"""Configuration loading."""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_config(path):
    """Load the YAML configuration and resolve relative paths against the repository root."""
    path = Path(path)
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg["_root"] = REPO_ROOT
    return cfg


def resolve(cfg, rel):
    """Return an absolute path for a path given relative to the repository root."""
    p = Path(rel)
    return p if p.is_absolute() else cfg["_root"] / p
