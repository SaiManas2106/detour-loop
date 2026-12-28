"""Post-score wording sensitivity audit. No selection by labels or predictions."""
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.agency_eval import DATA, frozen, report
from tools import full_notices  # registers the two immutable full-message batches

PRIOR = ("holdout", "advisories", "new_sample", "confirmation", "south-station",
         "real-boston", "real-recent", "real-network")


def earlier():
    for name in PRIOR:
        rows = json.loads((DATA / (name + ".json")).read_text(encoding="utf-8-sig"))
        if name == "south-station":
            rows = rows["notices"]
        elif name in ("holdout", "new_sample", "confirmation"):
            rows = [r for pair in rows for r in pair["rows"]]
        for r in rows:
            yield r["text"] if name == "real-network" else "\n\n".join(
                s for s in (r.get("header"), r["text"]) if s)


def letters(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalpha())


def sentences(text):
    return {s for s in map(letters, re.split(r"[.?!\n]+", text)) if len(s) >= 20}


def phrases(text):
    s = letters(text)
    return {s[i:i+40] for i in range(len(s)-39)}


def groups():
    # Keep both definitions fixed, including groups where the positive count is zero.
    known_sentences, known_phrases = set(), set()
    for raw in earlier():
        known_sentences.update(sentences(raw))
        known_phrases.update(phrases(raw))
    result = {"no_repeated_sentence": [], "no_repeated_40_letters": []}
    for r in frozen("real-whole"):
        if not (sentences(r["text"]) & known_sentences):
            result["no_repeated_sentence"].append(r["id"])
        if not (phrases(r["text"]) & known_phrases):
            result["no_repeated_40_letters"].append(r["id"])
    return result


if __name__ == "__main__":
    results = json.loads((DATA/"whole-first.json").read_bytes())["details"]
    for title, ids in groups().items():
        summary = report([r for r in results if r["id"] in ids])
        print(title, json.dumps(summary, sort_keys=True))
