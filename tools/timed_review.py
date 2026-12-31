"""Build the portable review study and summarize private, opt-in responses."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import evidence_trial as study

DEST = ROOT / "artifacts" / "Timed-review.html"
ORDER = ("lines", "absent", "unsure")
FORMAT = re.compile(r"(TR[12])-([AB])((?:-[0-9A-Z]{9}){6})-([0-9]{3})")
LOCK = "7c33d572745eb2fd70726fe4aa298f35ff304288cfa3a7e9e21d68f8a8f62e88"


def fingerprint(tasks):
    raw = json.dumps([study.RELEASE, tasks, [study.arm("A", i) for i in range(len(tasks))]],
                     sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def locked():
    tasks = study.plan()
    if fingerprint(tasks) != LOCK:
        raise ValueError("Version the study again before using changed content")
    return tasks


def checksum(text):
    """Catch transcription errors only. A code is neither anonymous nor encrypted."""
    total = 0
    for ch in text:
        total = (total * 37 + ord(ch)) % 997
    return total


def decode(code, tasks):
    match = FORMAT.fullmatch(code)
    if not match or checksum(code[:-4]) != int(match[4]):
        raise ValueError("Invalid response")
    intro, form, body, _ = match.groups()
    rows = []
    for i, block in enumerate(body[1:].split("-")):
        ms, bits = divmod(int(block, 36), 32768)
        pick = bits & 4095
        choice = bits >> 13
        if choice >= len(ORDER) or not ms:
            raise ValueError("Invalid response")
        rows.append(dict(step=i, picked=[n for n in range(12) if (pick >> n) & 1],
                         opened=bool(bits & 4096), choice=ORDER[choice], ms=ms))
    record = dict(release=study.RELEASE, form=form, answers=rows)
    study.score(record, tasks)
    return dict(record, introduction=intro)


def version(records):
    versions = {r.get("introduction") for r in records}
    if versions not in ({"TR1"}, {"TR2"}):
        raise ValueError("Analyze each introduction separately. No partial scores.")
    return next(iter(versions))


def read_codes(lines, tasks):
    records = []
    seen = set()
    for i, line in enumerate(lines, 1):
        code = line.strip()
        if code in seen:
            raise ValueError(f"Duplicate on line {i}. No partial scores.")
        try:
            records.append(decode(code, tasks))
        except ValueError:
            raise ValueError(f"Invalid response on line {i}. No partial scores.") from None
        seen.add(code)
    if records:
        version(records)
    return records


def report(records, tasks, *, verified=False):
    """One unit per reader. Include time spent on mistaken and unsure judgments."""
    if not records:
        return dict(status="no responses", received=0)
    intro = version(records)
    if not verified:
        return dict(status="check eligibility and distinct senders", received=len(records), introduction=intro)
    # Preserve the question scorer's strict schema. Never discard the cohort
    # until all codes in the batch have passed the same-version check.
    records = [{k: v for k, v in r.items() if k != "introduction"} for r in records]
    base = study.report(records, tasks)
    per_reader = [study.score(record, tasks) for record in records]
    totals = base["totals"]
    for arm, counts in totals.items():
        counts["median_reader_ms_per_question"] = round(median(
            result[arm]["ms"] / result[arm]["decisions"] for result in per_reader))
        counts["ms_per_verified"] = (round(counts["ms"] / counts["verified_exact"])
                                     if counts["verified_exact"] else None)
    if set(base["forms"]) != {"A", "B"}:
        return dict(status="one assignment only", introduction=intro, forms=base["forms"], totals=totals, paired=None)
    # The questions swap sides between A and B. Weight the two assignments equally.
    by_form = {form: [] for form in "AB"}
    quality = Counter()
    for record, scores in zip(records, per_reader, strict=True):
        full, pair = scores["full"], scores["pair"]
        difference = (full["ms"] - pair["ms"]) / 3
        by_form[record["form"]].append(difference)
        verified_delta = (pair["exact"] - pair["unverified_absence"] - full["exact"])
        quality["faster_with_no_verified_loss"] += int(difference > 0 and verified_delta >= 0)
        quality["faster_with_verified_loss"] += int(difference > 0 and verified_delta < 0)
        quality["same_or_slower"] += int(difference <= 0)
    medians = {k: median(v) for k, v in by_form.items()}
    paired = dict(ms_per_question_full_minus_assisted=round(sum(medians.values()) / 2),
                  by_assignment_ms={k: round(v) for k, v in medians.items()}, readers=quality)
    return dict(status="private descriptive comparison", introduction=intro, forms=base["forms"], totals=totals,
                balanced=base["balanced"], paired=paired)


def page(tasks):
    """Use exactly the existing question renderer and study conditions."""
    web = ROOT / "web"
    raw = (web / "evidence-trial.html").read_text(encoding="utf-8")
    top, original = raw.split('<h1>Which lines support the bulletin?</h1>', 1)
    _, body = original.split("</article>", 1)
    body, _ = body.split("function finish(){", 1)
    if body.count("__EXERCISE__") != 1 or "function render()" not in body:
        raise ValueError("Check original task renderer")
    payload = json.dumps(study.payload(tasks), ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    intro = (web / "time-consent.html").read_text(encoding="utf-8")
    end = (web / "time-response.js").read_text(encoding="utf-8")
    return (top.replace("Private editor exercise", "Volunteer study")
            .replace("</style>", (web / "time-review.css").read_text(encoding="utf-8") + "</style>")
            + intro + "</article>" + body.replace("__EXERCISE__", payload) + end + "</script></body></html>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stdin", action="store_true", help="Private codes, one per line")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--verified-external", action="store_true")
    args = parser.parse_args()
    tasks = locked()
    if args.stdin:
        try:
            rows = read_codes(sys.stdin, tasks)
            print(json.dumps(report(rows, tasks, verified=args.verified_external), indent=2))
        except (ValueError, UnicodeError) as error:
            parser.error("Invalid response encoding" if isinstance(error, UnicodeError) else str(error))
        return
    if args.verified_external:
        parser.error("Use --stdin with this option")
    html = page(tasks).encode("utf-8")
    if args.check:
        if not DEST.is_file() or DEST.read_bytes() != html:
            raise SystemExit("Missing or stale study")
    else:
        DEST.parent.mkdir(exist_ok=True)
        DEST.write_bytes(html)
    print("Six timed questions, no responses read.", DEST.name, hashlib.sha256(html).hexdigest())


if __name__ == "__main__":
    main()
