"""Compare exact closure reuse and a nearby unrelated proposal on identical text."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review as reader
from notice_demo import inspect
from tools import wayfinding_check as w, wayfinding_confirm as c

VERSIONS = {"before": reader.predict_wayfinding, "current": reader.predict_closures}
# Fictional, with equipment IDs varied independently of the track numbers.
FORMS = (
    ("de", "Station bridge", "Aufzug {id}, der zum Gleis 4 führt, ist außer Betrieb.", "4"),
    ("it", "Station platform", "Sarà fermo l’impianto di risalita (ascensore {id}) al binario 6.", "6"),
    ("de", "Transfer hall", "Der Fahrstuhl {id} am Bahnsteig 2 ist derzeit defekt.", "2"),
    ("it", "Entrance hall", "L’ascensore {id} della stazione di Porto è fuori servizio.", "8"),
)
CODES = ("37", "NQ012", "06", "H19", "31B", "017")


def demo():
    weights = reader.load()
    rows = []
    summary = {k: Counter(caught=0, extra=0, drafts=0) for k in VERSIONS}
    for code in CODES:
        for lang, label, pattern, distractor in FORMS:
            text = pattern.format(id=code)
            sample = dict(text=text, lang=lang, label=label, unit=code, edits=[])
            for proposed in (code, distractor):
                draft = f"Use lift {proposed}."
                for version, fn in VERSIONS.items():
                    source, target = fn(text, weights), fn(draft, weights)
                    actual = reader.compare_draft(text, draft, source, target)
                    if actual["draft"] != [proposed] or not actual["hold"]:
                        raise ValueError("Check draft evidence or manual hold")
                    count = summary[version]
                    count["drafts"] += 1
                    count["caught"] += int(code == proposed and actual["blocked"] == [code])
                    count["extra"] += int(code != proposed and bool(actual["blocked"]))
                # Compare the same pair through the live local editor entry point.
                result = inspect(text, draft)
                check = result["prose"]
                if (not check or not check["hold"] or result["affected"] != [code]
                        or check["blocked"] != actual["blocked"] or check["draft"] != [proposed]):
                    raise ValueError("Editor differs from comparison")
                sample["edits"].append(dict(text=draft, proposed=proposed, blocked=check["blocked"]))
            rows.append(sample)
    return dict(rows=rows, summary=summary)


def earlier(folder):
    examples, _ = w.where_lift.earlier_texts(folder)
    groups = {}
    for filename, rows in ((w.FILENAME, w.locked()), (c.FILENAME, c.locked())):
        groups.update(dict(w.p.check.captured(folder, filename, rows)))
    return examples | set(groups.values()), groups


def archive(folder):
    texts, fields = earlier(folder)
    names = {t: k for k, t in fields.items()}
    weights, counts = reader.load(), Counter()
    for text in sorted(texts):
        old, new = (v(text, weights) for v in VERSIONS.values())
        counts["passages"] += 1
        for key in old.keys() | new.keys():
            if key in ("access_points", "description_spans", "affected", "conflicts", "closure_links"):
                a, b = old.get(key, []), new.get(key, [])
                if any(v not in b for v in a):
                    raise ValueError("Earlier evidence lost in " + key)
                counts[key] += len(b) - len(a)
            elif old.get(key) != new.get(key):
                raise ValueError("Earlier passenger output changed in " + key)
        if old != new:
            print("Changed", names.get(text, w.p.audit.digest(text)[:12]))
            counts["changed"] += 1
    print("Archive", dict(counts))
    excluded = json.loads(w.EMBEDDED.read_bytes())
    for row in w.locked() + c.locked():
        if row["id"] in excluded:
            continue
        text = fields[row["id"]]
        for version, fn in VERSIONS.items():
            score = w.counts(row, w.extract(text, fn(text, weights)))
            if row["affected"] or row["unnumbered"]:
                print(row["id"], version, "affected", score["affected_correct"], "location", score["exact"])
            if score["affected_extra"] or score["passenger_extra"] or score["extra_prompt"]:
                raise ValueError("Extra ID or prompt on older location checks")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    args = cli.parse_args()
    packet = demo()
    for name, result in packet["summary"].items():
        print(name, dict(result))
    if args.captures:
        archive(args.captures)
