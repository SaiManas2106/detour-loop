"""Observe frozen decisions and constructed contrasts without modifying the reader."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lift_document
import lift_reflow
import lift_relations as rel
import multilingual_review
from notice_demo import inspect
from tools import rouen_review as rouen, shift_feeds, shuttle_review

nv = rouen.nv
REPORT = rouen.LABELS.with_name("closure-trace.json")
TRACE_DIGEST = "cc5733486d0fa74d498142de07d641e5e79b2ea7bfd5d2105f80ac2463b98461"
CODES = ("47", "BX47", "1ABC7", "1CMR5", "EK653", "1CMR4")
FORMS = ("{}", "({})", "du quai des Ormes ({})", "du quai des Ormes {}")
CUES = ("HS", "hors service", "indisponible")
LANGUAGES = {"fr": "Utilisez l’ascenseur {}.", "en": "Use lift {}."}


def frozen():
    if nv.reader_digest() != nv.READER:
        raise ValueError("Check the reader against c55d8b2 before running diagnostics")


def panel():
    rows = rouen.extend(shuttle_review.extend(nv.entries()))
    if len(rows) != 211 or len({r.digest for r in rows}) != len(rows):
        raise ValueError("Check the fixed panel at 5164804")
    return rows


def breakdown(rows, probes):
    """Count per passage and code. An unlabeled passage earns no closure credit."""
    totals = Counter()
    for row in rows:
        expected = row.roles[0][1]
        if expected is None:
            totals["unlabeled"] += 1
            continue
        gold = set(expected)
        before, current = (set(pair[1]) for pair in row.roles[1:])
        candidates = set(probes[row.digest])
        missed = gold - current
        totals.update(labeled=1, positives=int(bool(gold)), expected=len(gold),
                      correct=len(gold & current), extra=len(current - gold),
                      with_candidate=len(missed & candidates), without_candidate=len(missed - candidates),
                      outside=len((gold & current) - candidates),
                      lost=len((gold & before) - current), gained=len((gold & current) - before))
    return dict(totals)


def code_shape(code):
    return bool(rel.pattern(rel.ID).fullmatch(code))


def mention_trace(text, code):
    if text.count(code) != 1:
        raise ValueError("Need one literal occurrence")
    start = text.index(code)
    end = start + len(code)
    value = lift_reflow.unwrap(text)
    if value[start:end] != code:
        raise ValueError("Code offsets changed")
    matching = [role for m, role, *_ in rel.analyze(value)
                if (code, start, end) in m.units]
    bindings = [r.role for r in lift_document.bindings(rel.fold(value))
                if (r.code, r.start, r.end) == (code, start, end)]
    grouped = any(m.span("ids") == (start, end) for m in multilingual_review.GROUP.finditer(value))
    head, _, body = text.partition("\n")
    return dict(span=[start, end], shape=code_shape(code), in_heading=end <= len(head),
                heading_cue=bool(rel.WEST_DOWN.search(head)), body_cue=bool(rel.WEST_DOWN.search(body)),
                group=grouped, relation=matching, document=bindings)


def fabricate():
    for code in CODES:
        for i, form in enumerate(FORMS):
            for cue in CUES:
                yield code, str(i), cue, "Ascenseur " + form.format(code) + " " + cue + "."
        yield code, "tail", "HS", "Ascenseur du quai des Ormes HS (" + code + ")."
        yield code, "english", "closed", "Elevator " + code + " is closed."
        yield code, "use", "fr", LANGUAGES["fr"].format(code)


def contrasts():
    weights = nv.field.p.reader.load()
    observed = []
    for code, layout, cue, text in fabricate():
        response = nv.field.p.reader.predict(text, weights)
        output = nv.field.w.extract(text, response)
        observed.append([code, layout, cue, sorted(nv.coverage.candidates(text)),
                         output["affected"], output["passenger"]])
    return observed


def checks(text, code):
    result = []
    for proposed in (code, "82"):
        if proposed == "82" and proposed in text:
            raise ValueError("Control is present in the notice")
        for lang, template in LANGUAGES.items():
            decision = inspect(text, template.format(proposed))
            answer = decision["prose"]
            if answer is None:
                result.append([proposed, lang, None, None, None, "unavailable"])
            else:
                result.append([proposed, lang, answer["draft"], answer["blocked"],
                               answer["hold"], answer["status"]])
    return result


def paired_feeds(folder):
    pairs = {}
    manifest = json.loads(shift_feeds.INDEX.read_bytes())
    for feed, prefix in (("tdg-82677", "SA:"), ("tdg-83902", "alert:")):
        raw = (folder / "shift60" / (feed + ".pb")).read_bytes()
        record, selected = shift_feeds.screen(feed, raw)
        pinned, = [r for r in manifest["feeds"] if r["id"] == feed]
        if record != {k: v for k, v in pinned.items() if k != "retrieved"}:
            raise ValueError("Check Rouen feed version and candidate set")
        for ref in rouen.locked():
            wording, = selected[prefix + ref["event"]]
            pairs.setdefault(ref["id"], {})[feed] = shift_feeds.passage(wording)
    return pairs


def examine(folder):
    pairs = paired_feeds(folder)
    trace, added = {}, {}
    weights = nv.field.p.reader.load()
    saved = json.loads(rouen.READINGS.read_bytes())
    for ref, (key, text) in zip(rouen.locked(), rouen.inputs(folder), strict=True):
        if (key != ref["id"] or sha256(text.encode()).hexdigest() != ref["sha256"]
                or text != pairs[key]["tdg-83902"]):
            raise ValueError("Wrong rendered text or event")
        for version, fn in nv.panel.operators.VERSIONS.items():
            if nv.field.w.extract(text, fn(text, weights)) != saved[key]["readings"][version]:
                raise ValueError("Output differs from first reading")
        original = sorted(nv.coverage.candidates(text))
        added[ref["sha256"]] = original
        copy = pairs[key]["tdg-82677"]
        record = dict(original=ref["sha256"], processed=sha256(copy.encode()).hexdigest())
        if ref["affected"]:
            code, = ref["affected"]
            record.update(mention_trace(text, code), survives=code in copy, drafts=checks(text, code))
        trace[key] = record
    for ref, (key, text) in zip(shuttle_review.locked(), shuttle_review.sources(folder), strict=True):
        if ref["id"] != key or sha256(text.encode()).hexdigest() != ref["sha256"]:
            raise ValueError("Wrong Charlotte version")
        added[ref["sha256"]] = sorted(nv.coverage.candidates(text))
    return dict(sources=trace, candidates=added)


def validate(results, rows):
    sources = results["sources"]
    probes = json.loads(nv.coverage.RESULT.read_bytes())
    nv.coverage.summary(probes)
    extensions = {r["sha256"] for r in rouen.locked() + shuttle_review.locked()}
    if extensions != results["candidates"].keys() or extensions.intersection(probes):
        raise ValueError("Check added sources")
    probes.update(results["candidates"])
    if (set(probes) != {r.digest for r in rows} or len(probes) != len(rows)
            or set(sources) != {r["id"] for r in rouen.locked()}):
        raise ValueError("Incomplete panel")
    for ref in rouen.locked():
        row = sources[ref["id"]]
        if (row["original"] != ref["sha256"] or row["processed"] == row["original"]
                or bool(row.get("drafts")) != bool(ref["affected"])):
            raise ValueError("Review matched sources and labels")
        if ref["affected"]:
            code, = ref["affected"]
            if ([tuple(r[:2]) for r in row["drafts"]] != [(c, lang) for c in (code, "82") for lang in LANGUAGES]
                    or row["shape"] != code_shape(code) or row["span"][1] - row["span"][0] != len(code)):
                raise ValueError("Check occurrence and draft pairing")
    if results["grid"] != contrasts():
        raise ValueError("Constructed controls differ")
    return probes


def show(results, rows, probes):
    for group in sorted({r.group for r in rows}):
        section = [r for r in rows if r.group == group]
        print(group, breakdown(section, probes))
    for label, item in results["sources"].items():
        if "drafts" in item:
            print(label, {k: v for k, v in item.items() if k not in ("original", "processed")})
    by_form = {}
    for code, layout, cue, visible, affected, suggested in results["grid"]:
        by_form.setdefault((layout, cue), Counter()).update(n=1, proposed=code in visible,
            matched=affected == [code], recommended=suggested == [code],
            other=bool((set(affected) | set(suggested)) - {code}))
    for key, counts in by_form.items():
        print(key, dict(counts))
    print("Closure diagnostic, independent of passenger target", breakdown(rows, probes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, help="Recheck the original local inputs and feed comparison")
    parser.add_argument("--record", action="store_true", help="Save the diagnostic once after the plan is fixed")
    args = parser.parse_args()
    if args.record and (not args.captures or REPORT.exists()):
        parser.error("Recording requires original captures and no previous report")
    frozen()
    rows = panel()
    if args.captures:
        report = dict(examine(args.captures), grid=contrasts())
        if args.record:
            validate(report, rows)
            with REPORT.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(report, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if report != json.loads(REPORT.read_bytes()):
            raise ValueError("Diagnostic replay differs from saved results")
    raw = REPORT.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != TRACE_DIGEST:
        raise ValueError("Check diagnostic against the first saved trace")
    report = json.loads(raw)
    probes = validate(report, rows)
    show(report, rows, probes)


if __name__ == "__main__":
    main()
