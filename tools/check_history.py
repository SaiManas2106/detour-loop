"""Verify the stored comparisons by executing the original public reader snapshots.

Optional. Requires a full, trusted git clone with the listed commits.
The inputs passed to each reader contain only public text and a source ID or "".
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "e9e2389a0a8291d571e4c7c5f75e8ec8a13ad41f"
STUDIES = [
    ("agency-results", ["real-boston", "real-recent"], "5513d91e35fd253e9217674f15586c9557f0207a"),
    ("network-first", ["real-network"], "d0d7d46c0f3e6a1b88d31fd866d9b4d9fab87694"),
    ("whole-first", ["real-whole"], "188f6e8b2b4aac8d6c4b4b1b4feb82ef6fea693e"),
]
RUN = """
import json, sys, language
results = []
for text, source in json.load(sys.stdin):
    ids = {m['to'] for m in language.references(text, source)}
    results.append(sorted(ids - {source}))
print(json.dumps(results))
"""


def read(name):
    return json.loads((ROOT / "data" / (name + ".json")).read_bytes())


def check(commit):
    with tempfile.TemporaryDirectory(prefix="detour-history-") as tmp:
        base = Path(tmp).resolve()
        if base.parent != Path(tempfile.gettempdir()).resolve():
            raise ValueError("Unexpected temporary directory.")
        (base / "data").mkdir()
        for name in ("language.py", "data/language.json"):
            blob = subprocess.check_output(
                ["git", "--no-replace-objects", "show", commit + ":" + name], cwd=ROOT, timeout=20)
            (base / name).write_bytes(blob)
        for output, inputs, first in STUDIES:
            if commit not in (first, BASELINE):
                continue
            key = "prior" if commit == BASELINE else "reader"
            rows = [r for file in inputs for r in read(file)]
            packets = [[r["text"], r["lift"] or ""] for r in rows]
            raw = subprocess.check_output([sys.executable, "-B", "-E", "-S", "-c", RUN],
                input=json.dumps(packets).encode(), cwd=base, timeout=30)
            details = read(output)["details"]
            if ([str(r["id"]) for r in rows] != [str(d["id"]) for d in details]
                    or json.loads(raw) != [d[key] for d in details]):
                raise ValueError(f"{commit[:7]} differs from {output} ({key})")
            print("Verified", commit[:7], output, len(rows), key)


if __name__ == "__main__":
    for snapshot in [BASELINE] + [study[2] for study in STUDIES]:
        check(snapshot)
