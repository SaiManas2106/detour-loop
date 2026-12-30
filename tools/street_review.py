"""Frozen readers on the Detroit notice and Buffalo's two mirrored contingency directions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine
from tools import frozen_operators as frozen, transit_cabins as cabins

field = frozen.field
LABELS = cabins.LABELS.with_name("street-labels.json")
RESULTS = LABELS.with_name("street-readings.json")
FILENAME = "street-20261230.json"
LOCK = "549ec1c0dd5fedb6e9b46f637165f7e9d14f23e3493795405023897139d4bf70"
PDF = "f65ceb83e261e9da5ec42887837b458679e8a93dc5213e4c826da868fdfc71c3"


def locked():
    if sha256(LABELS.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != LOCK:
        raise ValueError("Check references against 7e7b2d9")
    cases = field.w.screen(LABELS, (), unique_issuers=False)
    history, patterns = field.gate.History(), set()
    for ref in frozen.locked() + cabins.locked():
        history.add(ref)
        patterns.add(ref["pattern"])
    for row in cases:
        if history.screen(row)["review"] != row["review"] or row["pattern"] in patterns:
            raise ValueError("Reused source or operator")
    return cases


def guide(path):
    """Optional independent rerun from the exact published PDF. No network or saved text."""
    if sha256(path.read_bytes()).hexdigest() != PDF:
        raise ValueError("Expected the locked Buffalo guide")
    from pypdf import PdfReader
    text = " ".join(PdfReader(path).pages[4].extract_text().split())
    title = "Elevator between Middle Level and Street Level ("
    start = text.index("Humboldt-Hospital Station " + title)
    end = text.index("Elevator between Middle Level and Track Level (Inbound and Outbound)", start)
    _, west, east = text[start:end].split(title)
    return [("buff-west", (title + west).strip()), ("buff-east", (title + east).strip())]


def prior(folder):
    archive = frozen.prior(folder)
    for batch in (frozen, cabins):
        archive.update(s for _, s in field.p.check.captured(folder, batch.FILENAME, batch.locked()))
    if len(archive) != 1584:
        raise ValueError("Incomplete prior archive")
    return archive


def replay(cases, inputs, history):
    for case, (key, text) in zip(cases, inputs, strict=True):
        if (case["id"] != key or case["sha256"] != field.p.audit.digest(text)
                or case["normalized"] != field.p.audit.role_audit.fingerprint(dict(text=text))):
            raise ValueError("Wrong source version")
    if field.w.overlap(inputs, history):
        raise ValueError("Overlapping passage")
    return field.w.analyze(cases, frozen.VERSIONS, history, inputs)


def scenario(edges, unavailable):
    """Edges are from reviewed headings and alternatives. Never assign equipment IDs."""
    conflicts = sorted((a, b) for a, b in edges if a in unavailable and b in unavailable)
    return dict(hold=[a for a, _ in conflicts], cycle=engine.has_cycle(conflicts))


def extracted_edges(cases, inputs, readings, version):
    """Use only heading identities supplied by the editor and highlighted destination words."""
    origins = {r["id"]: r["source_side"] for r in cases if r["unnumbered"]}
    names = {side + " side": side for side in origins.values()}
    texts = dict(inputs)
    edges = []
    for key, origin in origins.items():
        out = readings[key]["readings"][version]
        if len(out["places"]) != 1:
            return None
        a, b = out["places"][0]
        dest = names.get(texts[key][a:b].casefold())
        if not dest or not any(i <= a < b <= j for i, j in out["highlights"]):
            return None
        edges.append((origin, dest))
    return edges


def simulated_states(edges):
    return [scenario(edges, unavailable) for unavailable in ([], ["east"], ["west"], ["east", "west"])]


def verify(cases, readings):
    if list(readings) != [r["id"] for r in cases]:
        raise ValueError("Expected original source order")
    scores, coverage, edges = [], {}, []
    for row in cases:
        item = readings[row["id"]]
        if (item["digest"] != row["sha256"] or set(item["readings"]) != set(frozen.VERSIONS)
                or item["length"] <= 0):
            raise ValueError("Wrong passage or release")
        score = [[row["expected"], row["affected"]]]
        metrics = {}
        for version in frozen.VERSIONS:
            out = item["readings"][version]
            if any(not 0 <= a < b <= item["length"] for a, b in out["highlights"] + out["places"]):
                raise ValueError("Invalid source coordinates")
            if any(ids != sorted(set(ids)) for ids in (out["passenger"], out["affected"])):
                raise ValueError("Duplicate or unordered equipment")
            score.append([out["passenger"], out["affected"]])
            tally = field.w.counts(row, out)
            metrics[version] = dict(exact=tally["exact"], highlight=tally["highlight"],
                                    extra_prompt=tally["extra_prompt"],
                                    additional_places=sum(span != row.get("place") for span in out["places"]))
        coverage[row["id"]] = metrics
        if row["unnumbered"]:
            edges.append((row["source_side"], row["alternate_side"]))
        scores.append(score)
    # This map uses the locked source interpretation only. It never credits a missed model output.
    states = simulated_states(edges)
    if (any(s["hold"] or s["cycle"] for s in states[:-1])
            or states[-1] != dict(hold=["east", "west"], cycle=True)):
        raise ValueError("Unexpected fallback decisions")
    return dict(detroit=field.study.statistics(scores[:1]), buffalo=field.study.statistics(scores[1:]),
                locations=coverage, mapped_states=states)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--captures", type=Path, help="Local originals and full previous archive")
    source.add_argument("--guide", type=Path, help="Re-extract Buffalo from the pinned PDF with pypdf")
    parser.add_argument("--record", action="store_true", help="Initial private replay only")
    args = parser.parse_args()
    if args.record and not args.captures:
        parser.error("First readings require the prior archive")
    cases = locked()
    if args.captures:
        inputs = list(field.p.check.captured(args.captures, FILENAME, cases))
        actual = replay(cases, inputs, prior(args.captures))
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(actual, f, indent=2)
                f.write("\n")
    saved = json.loads(RESULTS.read_bytes())
    if args.captures and actual != saved:
        raise ValueError("First readings changed")
    if args.guide:
        expected = {r["id"]: saved[r["id"]] for r in cases[1:]}
        inputs = guide(args.guide)
        if replay(cases[1:], inputs, set()) != expected:
            raise ValueError("Buffalo readings changed")
    stats = verify(cases, saved)
    if args.guide or args.captures:
        for version in frozen.VERSIONS:
            edges = extracted_edges(cases, inputs, saved, version)
            result = simulated_states(edges) if edges is not None else "unresolved"
            print("Extracted destinations with supplied headings", version, result)
    print("New operator in Detroit:", field.decision(stats["detroit"]["passenger"]))
    for case, row in stats["locations"].items():
        print(case, row)
    print("Buffalo with editor-mapped connections:", stats["mapped_states"])


if __name__ == "__main__":
    main()
