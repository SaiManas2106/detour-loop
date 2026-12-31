"""Build the portable Pinecone and Sprite walkthrough and check its actual run record."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_watch import digest
from tools import citation_audit as audit, citation_run as run

OUTPUT = ROOT / "artifacts" / "Citation-review.html"
RUN = ROOT / "data" / "citation-run.json"
REVISION = "a687d6883fd13ea107986a9d316dde6f5bed03cb"
FILES = ["citation_search.py", "citation_watch.py", "pinecone_gateway.py", "tools/citation_run.py"]


def verify(record):
    # Compare exactly what was sent. Keep later UI and retrospective analysis separate.
    expected = dict(date="2026-12-31", revision=REVISION, files=FILES,
                    files_digest=digest({f: (ROOT / f).read_text(encoding="utf-8") for f in FILES}),
                    report=dict(run.exercise(), mode="sprite"))
    if expected != record:
        raise ValueError("Check the five-query Sprite run, source versions or recorded results")


def build():
    record = json.loads(RUN.read_bytes())
    verify(record)
    data = audit.material()
    scores, choices = audit.scores(*data)
    pools, questions, hits, labels, splits = data
    cases = {}
    for key, q in questions.items():
        cases[key] = dict(question=q["query"], group=splits[key], station=q["station"],
                          expected=labels[key], hits=hits[key], local=choices[key]["local"])
    return dict(cases=cases, documents={k: v["text"] for docs, _ in pools.values() for k, v in docs.items()},
                report=record["report"], totals={k: scores["all"][k]["complete"]
                                                 for k in ("local", "text", "meaning", "hybrid", "ties")})


def page(data):
    src = ROOT / "web"
    html = (src / "citation.html").read_text(encoding="utf-8")
    rules = ["default-src 'none'", "base-uri 'none'", "form-action 'none'", "connect-src 'none'"]
    for token, name, kind in (("@CSS@", "citation.css", "style"), ("@JS@", "citation.js", "script")):
        code = (src / name).read_text(encoding="utf-8")
        signature = b64encode(sha256(code.encode()).digest()).decode()
        rules.append(f"{kind}-src 'sha256-{signature}'")
        html = html.replace(token, code)
    encoded = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("<", r"\u003c")
    return html.replace("@POLICY@", "; ".join(rules)).replace("@DATA@", encoded).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build()
    output = page(data)
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != output:
            raise ValueError("Rebuild the citation review")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(output)
    print("Five recorded searches and two processes verified offline.", data["totals"], sha256(output).hexdigest())


if __name__ == "__main__":
    main()
