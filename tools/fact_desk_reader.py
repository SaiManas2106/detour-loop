"""Compare each active Pinecone candidate with its own question on the editor's laptop."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_watch import digest
from complete_answer import decide, read_all
from fact_desk import FactDesk
from tools import coverage_eval as cpu
from tools.fact_desk_audit import replay
from tools.review_question import private


def compare(question, lines, models=None, saved=None):
    """No label, ranking position or neighboring passage is sent to the local language model."""
    binding = digest([question, lines])
    if saved is None:
        scores = cpu.numbers(question, list(lines.values()), models)
        labels = read_all(question, lines)
    else:
        if saved["input"] != binding or saved["ids"] != list(lines):
            raise ValueError("Source, question or order changed. Review again.")
        scores, labels = saved["signals"], saved["labels"]
    signals = cpu.select_values(scores, {k: i for i, k in enumerate(lines)})
    old, new = decide(question, lines, signals, labels)
    return dict(input=binding, ids=list(lines), labels=labels, signals=scores,
                original=asdict(old), candidate=asdict(new))


def inspect(desk, parent, models=None, saved=None):
    """An advisory comparison on open items only. No mutation, replacement or certification."""
    ticket = desk.review(parent)
    lines = desk.pools[desk.questions[parent]["station"]][0]
    rows = {}
    for fact in ticket["facts"]:
        key, state = fact["id"], fact["state"]
        if state != "open":
            rows[key] = dict(state=state, evidence=fact["evidence"])
            continue
        ids = fact["order"].get("meaning", [])[:2]
        if not ids:
            rows[key] = dict(state="manual")
            continue
        rows[key] = compare(fact["query"], {k: lines[k]["text"] for k in ids}, models,
                            None if saved is None else saved[key])
    if ticket != desk.review(parent):
        raise ValueError("Draft changed during inference. Reload and review again.")
    return rows


def exercise(models=None, saved=None):
    if models is not None:
        models = cpu.Cpu(models)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "facts"
        data = replay(path)
        # Reconstruct a fresh queue with the same searches, before anyone has cited a fact.
        with FactDesk(Path(work) / "open", mode="recorded", **data) as fresh, \
                FactDesk(path, mode="recorded", **data) as reviewed:
            def deny(*_):
                raise ValueError("Attempted fresh lookup")

            def recorded(q, *_):
                return reviewed.retrieve(q["id"], deny)[1]

            for k in data["questions"]:
                fresh.retrieve(k, recorded)
            report = {}
            for k in fresh.groups:
                report.update(inspect(fresh, k, models, saved))
                if fresh.review(k)["status"] != "open":
                    raise ValueError("A proposal changed review state")
            reviewed.event("withdraw", "m01", 0, False)
            for k in ("N49", "N53"):
                report[k] = inspect(reviewed, k)
    return report


def print_results(rows, nested=False):
    for k, item in rows.items():
        if "state" in item:
            print(k, item["state"], *item.get("evidence", []))
        elif "candidate" in item:
            def action(d):
                return d["line"] or d["status"]
            print(k, "prior", action(item["original"]), "/ comparison", action(item["candidate"]),
                  "/ local readings", item["labels"])
        else:
            print("After withdrawal /", k)
            print_results(item, nested=True)
    if not nested:
        print("Editor review required. No citations changed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, help="Local CPU folder and the pinned loopback Llama service")
    parser.add_argument("--stdin", action="store_true", help="Local question and lines as JSON")
    args = parser.parse_args()
    if args.stdin:
        if not args.models:
            parser.error("Provide the installed models for new questions")
        q, lines, _ = private(sys.stdin)
        rows = {"local": compare(q, lines, cpu.Cpu(args.models))}
    elif args.models:
        rows = exercise(args.models)
    else:
        saved = json.loads((ROOT / "data/fact-desk-readings.json").read_bytes())
        rows = exercise(saved=saved)
        if rows != saved:
            raise ValueError("Different decisions in the recorded rehearsal")
    print_results(rows)
