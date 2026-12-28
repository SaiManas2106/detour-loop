"""Score station-level evidence offline. Raw first-party pages stay in artifacts."""
import argparse
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import location_reader
import station_watch as watch
from tools import dpp_snapshot as source
from tools.context_eval import metrics

FIRST = ROOT / "data" / "station-readings.json"


RETEST = FIRST.with_name("station-retest.json")


def substitutions(html, baseline):
    parser = watch.Sections(("h1","h2","h3","h4","th","p","td"))
    parser.feed(html)
    parser.close()
    # Permute digits across both lift codes and unrelated dimensions in the same fields.
    for offset in (3,7):
        shift = str.maketrans("0123456789","0123456789"[offset:]+"0123456789"[:offset])
        fields = [(t, re.sub(r"\d{3,4}", lambda m:m[0].translate(shift), line))
                  for t,line in parser.fields]
        shifted = watch.section_references(fields)
        wanted = [dict(s,ids=sorted(i.translate(shift) for i in s["ids"]))
                  for s in baseline["sections"]]
        if shifted["sections"] != wanted:
            raise ValueError("A changed number moved or disappeared")


def capture(index):
    if source.build() != index:
        raise ValueError("Source readings differ from the locked index")
    guides, revised = {}, {}
    for station in index["stations"]:
        slug = station["slug"]
        raw = (source.LOCAL / "dpp-guides" / (slug+".html")).read_bytes()
        revised[slug] = watch.references(raw.decode())
        substitutions(raw.decode(),revised[slug])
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
    return dict(guides=guides, controls=controls), revised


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


def check_results(index, first, result, revised):
    stations = index["stations"]
    first_guides = first["guides"]
    if set(first_guides)!=set(revised):
        raise ValueError("Missing or unexpected guides")
    for s in stations:
        k = s["slug"]
        ids = set(revised[k]["grouped"])
        if set(first_guides[k]["grouped"]) - ids:
            raise ValueError("Lost an original printed number")
        if sorted({i for r in revised[k]["sections"] for i in r["ids"]}) != revised[k]["grouped"]:
            raise ValueError("Missing evidence")
    held = [s for s in stations if not s["development"]]
    result["known_retest"] = metrics((watch.expected(s),set(revised[s["slug"]]["grouped"]))
                                    for s in held)
    merged = {k:dict(v,literal=first_guides[k]["literal"]) for k,v in revised.items()}
    result["retest_sweep"] = sweep(stations,merged)
    view = watch.overview(stations,revised)
    group = view["comparison"]
    result["pages"] = dict(all=view["guides"], single=view["single"]["pages"],
                           combined=group["pages"], coverage=len(group["gaps"]))
    # Lock both the original misses and the measured improvement. No tuning on this set.
    def counts(m):
        return m["correct"],m["extra"],m["missed"],m["exact"]
    if (len(held)!=36 or len(stations)!=45 or len(first["controls"])!=2
            or counts(result["controls"])!=(0,0,0,2)
            or counts(result["reserved"]["literal"])!=(59,5,14,26)
            or counts(result["reserved"]["grouped"])!=(64,5,9,29)
            or counts(result["known_retest"])!=(73,5,0,33)
            or result["sweep"]!=dict(runs=85,linked=dict(literal=69,grouped=76))
            or result["retest_sweep"]["linked"]["grouped"]!=85
            or result["pages"]!=dict(all=45,single=4,combined=5,coverage=3)
            or sorted(r["reason"] for r in group["flags"])!=["disagree","unavailable"]
            or not all(r["matched"] for r in group["flags"])):
        raise ValueError("Station audit changed. Review first readings and regression results.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", action="store_true", help="Also re-read local original captures")
    parser.add_argument("--save-retest",action="store_true",help="Save separate known-data readings once")
    args = parser.parse_args()
    index = json.loads(source.INDEX.read_bytes())
    first = json.loads(FIRST.read_bytes())
    if args.save_retest and (not args.captures or RETEST.exists()):
        parser.error("Recording requires local captures and no previous retest")
    if args.captures:
        original, revised = capture(index)
        if original != first:
            raise ValueError("First readings changed")
        if args.save_retest:
            with RETEST.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(revised,out,indent=2)
                out.write("\n")
        if json.loads(RETEST.read_bytes()) != revised:
            raise ValueError("Revised evidence changed")
    result = report(index,first)
    check_results(index, first, result, json.loads(RETEST.read_bytes()))
    for name,value in result.items():
        if name!="queue":
            print(name,value)


if __name__ == "__main__":
    main()
