"""Paths and loaders for config.yaml and paper/targets.json."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


def load_targets() -> dict:
    return json.loads((ROOT / "paper" / "targets.json").read_text(encoding="utf-8"))
