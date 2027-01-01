"""Replay the private run, compare reading lists and inspect fact-level withdrawals."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fact_desk import FactDesk
from tools import fact_desk_run as trial
from tools.fare_eval import pinned
from tools.shift_capture import require

PINS = {
    "fact_desk.py": "e4d0a39310e74c2bfac0c4f06ada49ffcc92a24ed5a55f9cff3e8822142af792",
    "tools/fact_desk_run.py": "2f06643112d980496d2aac236136e9734f56d4191246facf2512509d03e36705",
    "data/fact-desk-run.json": "c7b97d04627a0a222b8f8c2e42c612b198e149d5e209a5651e628027f2cfd5b5"
}
RECORD = ROOT / "data/fact-desk-run.json"
# The published key is unordered. Map its two members to their questions for the local audit.
FACTS = {"N01": ["orchard10", "orchard08"], "N04": ["larch11", "larch12"],
         "N49": ["m01", "m06"], "N53": ["m01", "m04"]}


def replay(path):
    pinned(PINS)
    data = trial.prepare()
    record = json.loads(RECORD.read_bytes())
    hits = trial.collect(path, data, "recorded", lambda q, *_: record["collect"][q["id"]])
    require(record["inputs"] == trial.PIN and hits == record["collect"], "Different input or rankings")
    return data


def audit():
    from tools.shift_audit import locked
    _, key = locked()
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "facts"
        data = replay(path)
        with FactDesk(path, mode="recorded", **data) as desk:
            reviews = {k: desk.review(k) for k in desk.groups}
            require(set(reviews) == set(FACTS), "Unexpected questions")
            for k, ids in FACTS.items():
                require(sorted(ids) == sorted(key[k]), "Earlier key disagrees")
            results = {}
            for channel in ("text", "combined", "meaning"):
                complete = [sum(set(key[k]) <= set(v["comparison"][channel][method])
                                for k, v in reviews.items()) for method in ("whole", "split")]
                individual = sum(f["order"][channel][:1] == [target] for k, v in reviews.items()
                                 for f, target in zip(v["facts"], FACTS[k], strict=True))
                results[channel] = [*complete, individual]
        resumed = trial.resume(path, data, "recorded")
        record = json.loads(RECORD.read_bytes())
        require(set(record) == {"inputs", "collect", "resume"} and record["resume"] == resumed,
                "Different outcome on restart")
    return results, resumed


def show(desk, parent):
    v = desk.review(parent)
    docs = desk.pools[desk.questions[parent]["station"]][0]
    print("\n" + v["whole"]["query"])
    print("Editor status /", v["status"])
    for mode, ids in v["comparison"]["meaning"].items():
        print("  Semantic", mode, " / ", ", ".join(ids) or "No candidates")
    for f in v["facts"]:
        candidates = f["order"]["meaning"]
        print(" ", f["id"], f["query"])
        print("    Editor /", f["state"], *f["evidence"])
        if f["state"] == "recheck":
            print("    Needs a fresh decision. No replacement selected.")
        elif candidates:
            first = candidates[0]
            print("    First candidate /", first, docs[first]["text"])


def tour(parent=None, remove=None):
    results, resumed = audit()
    print("Recorded Pinecone search. Four selected questions. Fictional drafts and scripted citations.")
    for name, (whole, split, facts) in results.items():
        print(f"{name:10} whole {whole}/4   split {split}/4   correctly assigned facts {facts}/8")
    print("12 saved searches reused on restart. No live requests during replay.")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "replay"
        data = replay(path)
        with FactDesk(path, mode="recorded", **data) as desk:
            for k in ([parent] if parent else ["N01", "N49"]):
                show(desk, k)
            line = remove or "m01"
            if line not in {i for docs, _ in desk.pools.values() for i in docs}:
                raise ValueError("Choose a line from these station drafts")
            affected = desk.event("remove", line, 0, False)
            print("\nWithdrawal exercise /", line, " / Reopened", ", ".join(affected) or "no cited facts")
            for k in sorted({i.split(".")[0] for i in affected}):
                show(desk, k)
            desk.event("return", line, 1, True)
            print("Restored / still awaiting an editor", ", ".join(desk.pending()) or "none")
            print("Private run with m01 / stale saves rejected", len(resumed["blocked"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", choices=FACTS)
    parser.add_argument("--withdraw")
    args = parser.parse_args()
    tour(args.question, args.withdraw)
