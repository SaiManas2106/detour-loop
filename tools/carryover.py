"""Recreate paired draft decisions and build the offline demonstration and trial."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review as reader
from tools import prose_audit as audit

LIFT = re.compile(r"\belevator\s+#?(\d+)\b", re.I)


def station(row):
    return re.split(r" elevator", row["header"], maxsplit=1, flags=re.I)[0]


def pairs(rows):
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate archive ID")
    eligible = [r for r in rows if r["lift"] and len(r["expected"]) == 1
                and r["lift"] != r["expected"][0] and "unavailable" in r["header"].lower()
                and r["lift"] in r["header"] and r["expected"][0] in r["text"]]
    options = [(a, b) for a in eligible for b in eligible
               if a["lift"] == b["expected"][0] and b["lift"] == a["expected"][0]
               and station(a).lower() == station(b).lower()
               and a["created"] < b["created"] and a["modified"] <= b["created"]]
    selected = {}
    for a, b in sorted(options, key=lambda x: (x[1]["created"], x[1]["id"],
                                             x[0]["modified"], x[0]["id"])):
        selected.setdefault(tuple(sorted((a["lift"], b["lift"]))), (a, b))
    return list(selected.values())


def decide(header, body, draft, source, weights):
    full = header + "\n" + body
    draft_reading = reader.predict(draft, weights)
    outcome = reader.compare_draft(full, draft, source, draft_reading)
    # Both baselines see raw text only. Neither has a labeled lift to look up.
    first = LIFT.search(header)
    mentioned = set(LIFT.findall(draft))
    return dict(status=outcome["status"], blocked=outcome["blocked"],
                movement_review=outcome["movement_review"],
                number_absent=any(not re.search(r"\b" + key + r"\b", full) for key in mentioned),
                header_match=bool(first and first[1] in mentioned))


def totals(records):
    def grade(d, field, key):
        if field == "reader":
            if d["status"] == "hold" and key in d["blocked"]:
                return "flag"
            return "clear" if d["status"] == "same" else "refer"
        return "flag" if d[field] else "clear"

    result = {}
    for name in ("number_absent", "header_match", "reader"):
        old = [grade(r["earlier"], name, r["lift"]) for r in records]
        same = [grade(r["matching"], name, r["lift"]) for r in records]
        result[name] = dict(caught=old.count("flag"), missed=len(old) - old.count("flag"),
                            false=same.count("flag"), referred_old=old.count("refer"),
                            referred_matching=same.count("refer"),
                            exact=old.count("flag") + same.count("clear"))
    return result


def prefix(mode, header, lift):
    return {"body": "", "full": header + "\n", "warning": f"Do not use Elevator {lift}.\n"}[mode]


def run(selected, mode="body"):
    records = []
    weights = reader.load()
    for a, b in selected:
        header, body = b["header"], b["text"]
        start = prefix(mode, header, b["lift"])
        source = reader.predict(header + "\n" + body, weights)
        records.append(dict(station=station(b), old_id=a["id"], new_id=b["id"], lift=b["lift"],
                            earlier=decide(header, body, start + a["text"], source, weights),
                            matching=decide(header, body, start + body, source, weights)))
    return dict(records=records, totals=totals(records))


def forms():
    """Each item visits all four conditions exactly once across forms."""
    def order(label):
        return sorted(range(12), key=lambda i: sha256(f"reuse-v1/{label}/{i}".encode()).digest())

    cells = order("cell")
    return {letter: [dict(index=i, earlier=bool((cells[i] ^ k) & 2),
                          assisted=bool((cells[i] ^ k) & 1)) for i in order(letter)]
            for k, letter in enumerate("ABCD")}


def payload(selected, results, extensions):
    def snapshot(row):
        date = datetime.fromtimestamp(row["created"], timezone.utc).date().isoformat()
        return dict(text=row["text"], date=date, proposed=row["expected"][0])

    if len(selected) < 12:
        raise ValueError("Too few unique lift pairs for balanced forms")
    examples = []
    for (a, b), record in zip(selected, results["records"], strict=True):
        if (a["id"], b["id"]) != (record["old_id"], record["new_id"]):
            raise ValueError("Unpaired archived text")
        examples.append(dict(**record, header=b["header"], old=snapshot(a), new=snapshot(b)))
    for mode, output in extensions.items():
        for sample, record in zip(examples, output["records"], strict=True):
            if (sample["old_id"], sample["new_id"]) != (record["old_id"], record["new_id"]):
                raise ValueError("Check body and full notice pairing")
            sample[mode] = dict(start=prefix(mode, sample["header"], sample["lift"]),
                                earlier=record["earlier"], matching=record["matching"])
    # Post-hoc stronger comparator. Removing an exact repeated header is cheap.
    # Keep it separate from the predeclared results and show it on every variant.
    stats = {}
    for mode, output in {"body": results, **extensions}.items():
        counts = dict(caught=0, false=0, referred_matching=0)
        for sample in examples:
            header = sample["header"]
            options = sample if mode == "body" else sample[mode]
            for key, body, measure in (("earlier", "old", "caught"), ("matching", "new", "false")):
                draft = options.get("start", "") + sample[body]["text"]
                mentioned = LIFT.findall(draft.removeprefix(header + "\n"))
                hit = bool((match := LIFT.search(header)) and match[1] in mentioned)
                counts[measure] += hit
                options[key] = dict(options[key], body_match=hit)
        counts["exact"] = counts["caught"] + len(examples) - counts["false"]
        stats[mode] = dict(**output["totals"], body_match=counts)
    return dict(examples=examples, forms=forms(), totals=stats)


def main():
    selected = pairs(audit.read("real-boston"))
    results = run(selected)
    if results != audit.read("assistance-reuse"):
        raise ValueError("Boston comparison changed. Review first results before replacing them.")
    extensions = {mode: run(selected, mode) for mode in ("full", "warning")}
    if extensions != audit.read("assistance-reuse-extended"):
        raise ValueError("Check the full notice and invented warning results")
    data = json.dumps(payload(selected, results, extensions), ensure_ascii=False).replace("<", "\\u003c")
    html = (ROOT / "web/carryover.html").read_text(encoding="utf-8")
    if html.count("__EXPERIMENT__") != 1:
        raise ValueError("Check trial template")
    path = ROOT / "artifacts/Carryover.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html.replace("__EXPERIMENT__", data), encoding="utf-8", newline="\n")
    score = results["totals"]["reader"]
    print(len(selected), "stations |", score["caught"], "named conflicts |",
          score["false"], "false conflict flags |", score["referred_matching"], "matching referrals")


if __name__ == "__main__":
    main()
