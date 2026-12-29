"""Offline comparison tree, excluded from the live reader."""
from functools import lru_cache
import json
from pathlib import Path

from clause_model import CLASSES, CUES, MIN_SCORE
from audience_role import allowed, rules

PATH = Path(__file__).with_name("data") / "audience-tree.json"


@lru_cache(maxsize=1)
def model():
    data = json.loads(PATH.read_bytes())
    if data["features"] != sorted(CUES) or data["roles"] != list(CLASSES):
        raise ValueError("Incompatible audience tree")
    return data["tree"]


def classify(keys, tree=None):
    node = model() if tree is None else tree
    while "cue" in node:
        node = node["yes" if node["cue"] in keys else "no"]
    counts = node["counts"]
    best = max(counts, key=counts.get)
    if counts[best] < MIN_SCORE * sum(counts.values()) or best not in allowed(keys):
        return "other"
    return best
