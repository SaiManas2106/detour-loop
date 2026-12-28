"""Verify the entry/exit comparison from stored predictions or local BART pages."""
import argparse
from collections import Counter, defaultdict
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.local_study import INPUT, sha, summarize
from local_reader import LocalError, identity
import direction_reader as reader

REPORT = ROOT / "data" / "directions-first.json"
EXCLUDED = {"12th", "16th", "19th", "warm", "ashb", "wdub"}
PAGES = "11ce05ec2d9f8bcae98b4975c4a759c094d4d00c716e6ffd2cda87e6a3e8369c"
SECOND = "b8f389de41f9181a1ee5290d2b0129b8f827e121fbf5630c9c59c537169f339b"
PATTERN = re.compile(r"^can['’]t\s+(enter|exit)\s+station\b\s*:?\s*(.*)$", re.I)


def extract(page):
    section = page.split("Elevator Outage Options", 1)[-1].split("</article>", 1)[0]
    for content in re.findall(r"<li\b[^>]*>(.*?)</li>", section, re.I | re.S):
        text = " ".join(unescape(re.sub(r"<[^>]+>", "", content)).split())
        match = PATTERN.fullmatch(text)
        if match and match[2]:
            yield match[1].lower(), match[2]


def files():
    sources = sorted((INPUT / "na").glob("????.html"))
    pages = [p for p in sources if p.stem not in EXCLUDED]
    digest = sha("".join(p.stem + hashlib.sha256(p.read_bytes()).hexdigest() for p in pages))
    if digest != PAGES or len(sources) != 50:
        raise ValueError("Check original source list")
    return sources


def paired():
    raw = (INPUT / "directions-second.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SECOND:
        raise ValueError("Changed independent extraction")
    second = Counter((r["code"], r["role"], r["text"]) for r in json.loads(raw))
    source = defaultdict(list)
    known = set()
    for path in files():
        for role, body in extract(path.read_text(encoding="utf-8")):
            if path.stem in EXCLUDED:
                known.add(body)
            else:
                source[body].append((path.stem, role))
    first = Counter((code, role, t) for t, pairs in source.items() for code, role in pairs)
    if first != second:
        diffs = [(code, role, sha(body)[:8]) for code, role, body in (first-second) + (second-first)]
        raise ValueError(f"Different source extractions {len(diffs)} {diffs[:10]}")
    return source, known


def records():
    source, known = paired()
    docs = {}
    for text in sorted(source.keys() - known, key=sha):
        pairs = source[text]
        docs[sha(text)] = text
    stats = dict(pages=44, eligible_pages=len({p for rows in source.values() for p, _ in rows}),
                 bullets=sum(map(len, source.values())), unique_bodies=len(source),
                 overlap=len(source.keys() & known), evaluated=len(docs))
    rows = []
    for i, (digest, text) in enumerate(docs.items(), 1):
        pairs = source[text]
        codes = sorted({p for p, _ in pairs})
        # Descriptive only. Remove numbers and compare short openings so
        # repeated instructions with different destinations stay visible.
        words = re.sub(r"\d+", "#", text.casefold()).split()
        rows.append(dict(id=f"route-{i:03d}", sha256=digest, pages=codes,
                         opening=sha(" ".join(words[:6])),
                         expected=sorted({role.upper() for _, role in pairs})))
    return docs, rows, stats


def measures(rows):
    by_role = {}
    for role in ("ENTER", "EXIT"):
        keys = ["expected", "baseline", "model", "combined"]
        subset = [{**r, **{k: [role] if role in r[k] else [] for k in keys}} for r in rows]
        by_role[role] = summarize(subset)
    grouped = {}
    for r in rows:
        grouped.setdefault(r["opening"], r)
    return dict(all=summarize(rows), roles=by_role, distinct_openings=summarize(list(grouped.values())))


def capture(path):
    if path.exists():
        raise ValueError("Keep the first run")
    texts, rows, stats = records()
    runtime = identity()
    runtime["prompt_sha256"] = sha(reader.PROMPT)
    print("New content", stats, flush=True)
    # Private journal permits resuming an interrupted process without
    # rerunning already scored passages or picking the best of several runs.
    journal = INPUT / "direction-first.jsonl"
    earlier = {}
    if journal.exists():
        for line in journal.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item["runtime"] != runtime or item["sha256"] in earlier or item["sha256"] not in texts:
                raise ValueError("Incompatible partial capture")
            earlier[item["sha256"]] = item["result"]
    with journal.open("a", encoding="utf-8", newline="\n") as out:
        for i, (digest, text) in enumerate(texts.items(), 1):
            if digest not in earlier:
                failed = False
                try:
                    labels, elapsed = reader.infer(text)
                except LocalError:
                    labels, elapsed, failed = [], None, True
                result = dict(ms=elapsed, failure=failed, **reader.compare(text, labels))
                out.write(json.dumps(dict(sha256=digest, runtime=runtime, result=result)) + "\n")
                out.flush()
                earlier[digest] = result
            if i % 20 == 0:
                print(i, "local decisions", flush=True)
    for r in rows:
        r.update(earlier[r["sha256"]])
    report = dict(pages_sha256=PAGES, runtime=runtime, sampling=stats, summary=measures(rows), details=rows)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


def verify(report, inputs=False):
    from local_reader import DIGEST
    rows = report["details"]
    stats = report["sampling"]
    if (report["pages_sha256"] != PAGES or report["runtime"]["digest"] != DIGEST
            or report["runtime"]["prompt_sha256"] != sha(reader.PROMPT)
            or len({r["sha256"] for r in rows}) != stats["evaluated"]
            or len(rows) != stats["unique_bodies"] - stats["overlap"]
            or report["summary"] != measures(rows)):
        raise ValueError("Check sample, model identity or metrics")
    for row in rows:
        if (row["combined"] != (row["baseline"] or row["model"])
                or not all(re.fullmatch(r"[a-z0-9]{4}", p) and p not in EXCLUDED for p in row["pages"])
                or any(row[k] not in ([], ["ENTER"], ["EXIT"]) for k in ("model", "baseline"))
                or row["expected"] not in (["ENTER"], ["EXIT"], ["ENTER", "EXIT"])):
            raise ValueError("Unexpected labels or source")
    if inputs:
        texts, source, totals = records()
        if totals != stats:
            raise ValueError("Changed source counts")
        for r, original in zip(rows, source, strict=True):
            original.update(reader.compare(texts[r["sha256"]], r["model"]))
            if not all(r[k] == v for k, v in original.items()):
                raise ValueError("Changed decision or text")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    path = REPORT
    if args.capture:
        path = INPUT / REPORT.name
        capture(path)
    report = json.loads(path.read_bytes())
    verify(report, args.inputs)
    for name, result in report["summary"]["all"]["metrics"].items():
        print(name, result["tp"], "correct", result["fp"], "extra", result["fn"], "missed")
    print("Verified", len(report["details"]), "masked instructions from stored predictions")
