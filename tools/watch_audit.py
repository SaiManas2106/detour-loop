"""Score station-level evidence offline. Raw first-party pages stay in artifacts."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import location_reader
import station_watch as watch
from tools import dpp_snapshot as source
from tools.context_eval import metrics

FIRST = ROOT / "data" / "station-readings.json"


def capture(index):
    if source.build() != index:
        raise ValueError("Source readings differ from the locked index")
    guides = {}
    for station in index["stations"]:
        slug = station["slug"]
        raw = (source.LOCAL / "dpp-guides" / (slug+".html")).read_bytes()
        guides[slug] = dict(sha256=source.digest(raw), **watch.read_guide(raw.decode()))

    # Two lift-out rows give negative controls for recommendations, one template.
    lines = (source.LOCAL / "prague-indexed.txt").read_text(encoding="utf-8").splitlines()
    weights = location_reader.load()
    controls = []
    for line in lines:
        match = source.ROW.fullmatch(line)
        if match and match[1]=="Výtah" and source.status(line)=="out":
            model = location_reader.predict(line,weights)["model"]
            controls.append(dict(sha256=source.digest(line.encode()), outage=match[2],
                                 expected=[], predicted=sorted(model)))
    return dict(guides=guides, controls=controls)


def score(stations, readings):
    result = dict(stations=len(stations))
    for method in ("literal","grouped"):
        result[method] = metrics((watch.expected(s), set(readings[s["slug"]][method]))
                                 for s in stations)
    return result


def first_shapes(stations, readings):
    shapes = {}
    for s in stations:
        shapes.setdefault(readings[s["slug"]]["shape"],s)
    return list(shapes.values())


def sweep(stations, readings):
    # All other lift records are held constant. Repeat IDs at one station move together.
    runs = 0
    matched = dict(literal=0,grouped=0)
    for s in stations:
        for code in sorted(watch.expected(s)):
            runs += 1
            cases = []
            for t in stations:
                rows = []
                for row in t["assets"]:
                    affected = t["slug"]==s["slug"] and row["id"]==code and row["type"]=="lift"
                    state = "out" if affected else "listed"
                    rows.append(dict(row,direct=state,indexed=state))
                cases.append(dict(t,assets=rows))
            for method in matched:
                result = watch.reconcile(cases, readings, method)
                active = [(r["slug"],r["id"]) for r in result if r["reason"]!="unlisted"]
                if active != [(s["slug"],code)]:
                    raise ValueError("The changed asset was lost or assigned to another station")
                matched[method] += sum(r["matched"] for r in result if r["reason"]=="unavailable")
    return dict(runs=runs,linked=matched)


def report(index, first):
    counts = source.validate(index)
    rows = index["stations"]
    guides = first["guides"]
    if {s["slug"] for s in rows} != set(guides):
        raise ValueError("Missing or repeated station")
    if len({v["sha256"] for v in guides.values()}) != len(rows):
        raise ValueError("Repeated guide content")
    for g in guides.values():
        if sorted({i for sec in g["sections"] for i in sec["ids"]}) != g["grouped"]:
            raise ValueError("Evidence and output disagree")
    dev = [s for s in rows if s["development"]]
    held = [s for s in rows if not s["development"]]
    known = {guides[s["slug"]]["shape"] for s in dev}
    novel = [s for s in held if guides[s["slug"]]["shape"] not in known]
    return dict(counts=dict(counts), development=score(dev,guides), reserved=score(held,guides),
                first_per_shape=score(first_shapes(held,guides),guides),
                new_shapes=score(novel,guides),
                controls=metrics((set(r["expected"]),set(r["predicted"])) for r in first["controls"]),
                queue=watch.reconcile(rows,guides), sweep=sweep(rows,guides))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", action="store_true", help="Also re-read local original captures")
    parser.add_argument("--record", action="store_true", help="Write first readings once")
    args = parser.parse_args()
    index = json.loads(source.INDEX.read_bytes())
    if args.record:
        if not args.captures or FIRST.exists():
            parser.error("Recording requires local captures and no previous reading")
        first = capture(index)
        with FIRST.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(first,out,indent=2)
            out.write("\n")
    else:
        first = json.loads(FIRST.read_bytes())
        if args.captures and capture(index) != first:
            raise ValueError("First readings changed")
    result = report(index,first)
    for name,value in result.items():
        print(name,value)


if __name__ == "__main__":
    main()
