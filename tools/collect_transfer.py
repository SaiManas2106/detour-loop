"""Verify the sealed sources and journal first responses on loopback only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import outage_followup as old
from tools.outage_study import normalized, earlier, sha, local, role
from language import canonical
from outage_tokens import EXPANDED
import mention_llama as ml
import mention_model as mm

DATA = ROOT / "data"
FOLDER = ROOT / "artifacts/outage11"
LOCK = json.loads((DATA / "agency-lock.json").read_bytes())


def norm(items):
    return sorted(set(canonical(x) or x.upper() for x in items))


def sources(folder=FOLDER, lock=LOCK, previous=()):
    known = earlier()
    known.update(normalized(r["text"]) for batch in old.originals().values() for r in batch)
    known.update(normalized(r["text"]) for r in mm.training())
    known.update(normalized(r[0]) for r in ml.EXAMPLES)
    known.update(normalized(r["text"]) for r in previous)
    found = {}
    for group, files in lock["files"].items():
        doc = {}
        for file, digest in files.items():
            raw = (folder / group / (file + ".json")).read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError(f"{group} {file} changed")
            doc[file] = json.loads(raw)
        rows = doc["rows"]
        if doc["blind"] != [{k: r[k] for k in ("id", "agency", "station", "url", "text")} for r in rows]:
            raise ValueError("Check blind copy")
        second = {r["id"]: norm(r["expected"]) for r in doc["second"]}
        if len(second) != len(rows) or len(second) != len(doc["second"]):
            raise ValueError("Incomplete labels")
        for r in rows:
            key, label = r["id"], norm(r["expected"])
            if label != second[key]:
                label = norm(lock["resolved"][key])
            elif key in lock["resolved"]:
                raise ValueError("Unexpected override")
            body = normalized(r["text"])
            if body in known or key in found or not body:
                raise ValueError("Check overlap " + key)
            known.add(body)
            found[key] = dict(r, group=group, expected=label)
    return list(found.values())


def identify():
    return sha(json.dumps([ml.messages(""), ml.SCHEMA, role.messages([]), role.SCHEMA], sort_keys=True))


def capture():
    rows = sources()
    runtime = local.identity()
    runtime.pop("prompt_sha256")
    journal = FOLDER / "first.jsonl"
    signature = dict(runtime=runtime, prompts=identify(), lock=sha(json.dumps(LOCK)))
    prior = [json.loads(s) for s in journal.read_bytes().splitlines()] if journal.exists() else []
    cache = {}
    with journal.open("a", encoding="utf-8", newline="\n") as out:
        for i, row in enumerate(rows):
            text = row["text"]
            info = dict(id=row["id"], sha256=sha(text), **signature)
            if i < len(prior):
                if any(prior[i][k] != v for k, v in info.items()):
                    raise ValueError("Changed capture")
                continue
            before, after = role.infer(text, EXPANDED), ml.infer(text, cache)
            out.write(json.dumps(dict(**info, prior=before["votes"], votes=after["votes"])) + "\n")
            out.flush()
            if i % 10 == 0:
                print(i + 1, len(cache), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    if args.capture:
        capture()
    else:
        print(len(sources()), "verified inputs")
