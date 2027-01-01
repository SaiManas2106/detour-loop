"""Evaluate the frozen selected-source check on the second, separate panel."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import context_guard_eval as audit, selected_panel as panel

SCORES = panel.DATA / "selected-context-scores.json"
RESULT = panel.DATA / "selected-context-decisions.json"


def calculate(batch, signals):
    return audit.calculate(batch, signals, selected_only=True)


def run(folder=None, online=False, models=None, record=False):
    return audit.run_study(panel, SCORES, RESULT, calculate, folder, online, models, record)


if __name__ == "__main__":
    audit.cli(run, __doc__, 4)
