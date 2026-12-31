"""A reproducible, offline editorial briefing. The rankings and model readings are fixed."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import language_queue, staged_review

OUT = ROOT / "artifacts" / "Editor-briefing.html"
REPORT = ROOT / "docs" / "editor-briefing.md"


def paired(row):
    truth = set(row["expected"])
    pine, word = (row["order"][key][:2] for key in ("pine", "word"))
    if (len(set(pine)) != 2 or len(set(word)) != 2 or len(truth) != len(row["expected"])
            or not truth.issubset(row["order"]["source"])):
        raise ValueError("Check first two or label coverage")
    outcome = {(True, True): "both", (True, False): "pine", (False, True): "word", (False, False): "neither"}
    result = outcome[truth.issubset(pine), truth.issubset(word)] if truth else "absent"
    return dict(id=row["id"], station=row["station"], result=result, pine=pine, word=word,
                missing_pine=sorted(truth - set(pine)), missing_word=sorted(truth - set(word)))


def tally(rows):
    counts = Counter(r["result"] for r in rows)
    return dict(questions=len(rows), supported=len(rows) - counts["absent"], absent=counts["absent"],
                both=counts["both"], neither=counts["neither"], only_pine=counts["pine"], only_word=counts["word"],
                pine=counts["both"] + counts["pine"], word=counts["both"] + counts["word"],
                delta=counts["pine"] - counts["word"])


def compare(data, public=None):
    rows, totals, examples = [], {}, []
    if public is not None:
        subset = [q for q in public if q["split"] in staged_review.SIZES]
        lookup = {q["id"]: q for q in subset}
        if len(lookup) != len(subset):
            raise ValueError("Repeated question in public replay")
    for split, expected in staged_review.SIZES.items():
        group = []
        for original in data["sets"][split]:
            r = paired(original)
            if public is not None:
                saved = lookup.pop(r["id"], None)
                if (not saved or saved["split"] != split or saved["station"] != r["station"]
                        or saved["query"] != original["question"] or saved["expected"] != original["expected"]
                        or saved["bm25"] != r["word"]
                        or [d["id"] for d in saved["docs"]] != original["order"]["pine"]
                        or any(d["text"] != data["docs"][d["id"]] for d in saved["docs"])):
                    raise ValueError("Pair or text differs from the public exercise")
            group.append(r)
            if r["id"] in ("glenR04", "forgeR01"):
                examples.append(dict(r, question=original["question"], reason=original["reason"],
                                     text={i: data["docs"][i] for i in sorted(set(r["word"] + r["pine"]))}))
        if len(group) != expected:
            raise ValueError("Check the two batches")
        totals[split] = tally(group)
        rows.extend(group)
    if (public is not None and lookup) or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Check the coverage of the public exercise")
    omit = {s: tally([r for r in rows if r["station"] != s]) for s in sorted({r["station"] for r in rows})}
    if {r["id"]: r["result"] for r in examples} != {"glenR04": "pine", "forgeR01": "word"}:
        raise ValueError("The worked examples changed")
    return dict(rows=rows, totals=totals, overall=tally(rows), omit=omit,
                examples=sorted(examples, key=lambda x: x["id"], reverse=True))


def build(public=None):
    return dict(search=compare(staged_review.build(), public), language=language_queue.build())


def facts(data):
    s, l = data["search"], data["language"]
    n, m = s["overall"], l["counts"]
    deltas = [row["delta"] for row in s["omit"].values()]
    conflict, = [e for e in l["events"] if e["conflicts"]]
    if conflict["conflicts"] != ["901"] or conflict["alert"] != "1053542":
        raise ValueError("Review the conflict story")
    return dict(answerable=n["supported"], pine=n["pine"], word=n["word"], neither=n["neither"],
                only_pine=n["only_pine"], only_word=n["only_word"], no_answer=n["absent"],
                min_gain=min(deltas), max_gain=max(deltas), **m)


def report(data):
    s, l = data["search"], data["language"]
    f = facts(data)
    lines = ["# What changes for a bulletin editor?", "",
             "A station bulletin is a short passenger notice. An editor needs to find every instruction and catch any conflicting directions before publishing.",
             "", "## Which fact would an editor see sooner?", "",
             "Open the [decision exercise](https://saimanas2106.github.io/detour-loop/demo/#decision). At Glen the editor needs both directions and proof of payment. Choose the list that covers both. At Forge try the same check for two successive lifts. The winning search changes.",
             "", "Each method gets the same two lines of screen space. Both sets were already known before this [paired comparison](directory-plan.md). The reference key scores the lists only after ranking. The 32 development questions are excluded.",
             "", "| Fictional questions | Answerable | Both complete | Pinecone only | BM25 only | Neither complete | No answer in draft |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for label, n in [("Earlier 40", s["totals"]["test"]), ("Later 45", s["totals"]["follow"]), ("All 85", s["overall"])]:
        lines.append(f"| {label} | {n['supported']} | {n['both']} | {n['only_pine']} | {n['only_word']} | {n['neither']} | {n['absent']} |")
    lines += ["", f"**{f['pine']} vs {f['word']} of {f['answerable']}** answerable questions had every fact visible in two lines. All {f['no_answer']} unsupported questions still consume two slots per method. Search results cannot prove a fact is missing. Inspect the complete draft before making that call.",
              "", "### Every incomplete pair on an answerable question", "",
              "| Question | Required line absent from Pinecone | Required line absent from BM25 |",
              "|---|---|---|"]
    for r in s["rows"]:
        if r["result"] not in ("both", "absent"):
            lines.append(f"| {r['id']} | {', '.join(r['missing_pine']) or 'Complete'} | {', '.join(r['missing_word']) or 'Complete'} |")
    lines += ["", "### Does one station explain the difference?", "",
              "Each row removes that station from both batches together. The same documents can appear in both batches. These omissions test sensitivity within this sample. They provide no independent human timing or new-operator test.",
              "", "| Station omitted | Remaining answerable | Pinecone complete | BM25 complete | Difference |",
              "|---|---:|---:|---:|---:|"]
    for station, counts in s["omit"].items():
        lines.append(f"| {station.title()} | {counts['supported']} | {counts['pine']} | {counts['word']} | {counts['delta']:+d} |")
    lines += ["", "## When should the editor stop and verify?", "",
              "**South Station, 901.** The Simplified Chinese model reading proposed 901. The English reading marked it unavailable. The original source identifies 901 as affected. This was an extraction error. The flag asks a person to check the original. It does not accuse the operator of giving conflicting directions.",
              "", f"The local check groups {f['views']} language views into {f['events']} source events. It flags {f['flagged']} events for an ID disagreement or missing heading. All {f['alternative_flagged']} views with wrong or incomplete replacement sets belong to flagged events. So do {f['closure_flagged']} of {f['closure_errors']} views with closure errors. At Lynn all eight versions missed the same closure IDs. Agreement alone cannot catch that failure.",
              "", f"Across {f['missing_events']} events, {f['missing_titles']} descriptions lack a heading in their language. In {f['absent_number']} views the affected number is absent entirely. Check the original heading separately. Never silently insert another language's text.",
              "", "This review rule was designed after observing these errors. It cannot change the frozen reader's results. The [locked labels](notice-language-plan.md) come from one historical Boston feed, with AI-assisted interpretation. Repeated language variants do not establish precision on unfamiliar operators.",
              "", "### Frozen ID extraction on the same captured text", "",
              "Each group shows correct, extra and missed ID links. Empty denominators remain undefined. English is included in the full group. The other language tags are regional or script variants.",
              "", "| Views | Replacement before | Replacement frozen | Affected before | Affected frozen |",
              "|---|---|---|---|---|"]
    for lang, group in l["metrics"].items():
        def cell(role, version):
            return language_queue.study.nv.line(group[role], version)
        values = [cell(role, version) for role in ("passenger", "affected") for version in ("before", "current")]
        lines.append("| " + lang + " (" + str(group["passenger"]["n"]) + ") | " + " | ".join(values) + " |")
    lines += ["", "## Reproduce", "",
              "Run `python -B tools/editor_briefing.py` and open `artifacts/Editor-briefing.html`. Use `--check` to compare the export. The page uses archived readings and fictional search questions. No accounts or network calls are needed.",
              "", "Run `python -B tools/language_queue.py` for the recorded queue, or add `--feed path/to/alerts.pb` for a local GTFS Realtime protobuf snapshot with the optional GTFS bindings installed. The latter compares language fields within each alert and reports original IDs and flags without sending data. Keep private feed results local. The [directory recount](../tools/directory_screen.py) and [language replay](../tools/notice_languages.py) accept `--captures artifacts` only with the original private captures.",
              "", "Data provided by MassDOT through the MBTA. Historical editorial exercise. No service or travel guarantee.", ""]
    return "\n".join(lines)


def page(data):
    s, l = data["search"], data["language"]
    public = dict(examples=s["examples"], overall=s["overall"], events=l["events"], facts=facts(data))
    encoded = json.dumps(public, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    html = (ROOT / "web" / "editor-briefing.html").read_text(encoding="utf-8")
    if html.count("__EVIDENCE__") != 1:
        raise ValueError("Check briefing template")
    return html.replace("__EVIDENCE__", encoded)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build()
    if report(data) != REPORT.read_text(encoding="utf-8"):
        raise ValueError("Reconcile briefing with the paired evidence")
    raw = page(data).encode("utf-8")
    if args.check:
        if OUT.read_bytes() != raw:
            raise ValueError("Stale rehearsal copy")
    else:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_bytes(raw)
    print(OUT.name, facts(data))


if __name__ == "__main__":
    main()
