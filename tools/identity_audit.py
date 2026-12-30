"""Offline diagnostic only. Never change a reader decision or provide route advice."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import closure_evidence as closures
import multilingual_review as multi
from notice_demo import inspect
from tools import numbered_validation as validation

scope = validation.scope
RESULT = scope.LABELS.with_name("identity-audit.json")
EVIDENCE = "b6cafe4f94c3667e87bbd753be63330f8dd124609e6af0dca9b5d3e97767a23e"
PRINTED = re.compile(r"\s*Ascensor\s+(?:N°\s*)?(\d+)\b", re.I)
HEADING = re.compile(r"Chiusura dell’ascensore n\. (\d+)\b")
STEPS = ("group", "closure_label", "adjacent_fault", "candidate", "affected")
DRAFTS = ("compared", "held", "blocked", "unavailable")


def recorded():
    raw = RESULT.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != EVIDENCE:
        raise ValueError("Check archived first results")
    return json.loads(raw)


def station_records(feed):
    """Extract evidence for this snapshot only. Never treat a suffix as the printed ID."""
    result = {}
    for line in feed:
        for station in line["estaciones"]:
            group = (line["idLinea"], station["idEstacion"])
            if group in result:
                raise ValueError("Repeated station")
            units = {}
            for entry in station["accesos"]:
                if not re.search("ascensor|elevador", entry["descripcion"], re.I):
                    continue
                match = PRINTED.match(entry["descripcion"])
                if not match or match[1] in units or type(entry["funcionando"]) is not bool:
                    raise ValueError("Unknown ID, ambiguous station or missing status")
                units[match[1]] = [entry["nombre"].strip(), entry["funcionando"]]
            result[group] = units
    return [[line, station, units] for (line, station), units in result.items() if units]


def suffix(name):
    match = re.fullmatch(r"A([0-9]+)", name)
    return match[1] if match else None


def identity_report(stations):
    """Try each lift as the only stopped one at its station, preserving leading zeros."""
    seen, counts = set(), Counter()
    for line, station, units in stations:
        if (line, station) in seen or not units:
            raise ValueError("Duplicate or empty station")
        seen.add((line, station))
        bad = False
        for printed, (code, working) in units.items():
            if not re.fullmatch("[0-9]+", printed) or type(working) is not bool:
                raise ValueError("Check printed ID or operating flag")
            proposed = suffix(code)
            kind = ("missing" if proposed is None else "same" if proposed == printed
                    else "other" if proposed in units else "unknown")
            counts["simulated_" + kind] += 1
            if not working:
                counts["stopped_" + kind] += 1
            bad |= kind == "other"
        counts["stations_with_swap"] += int(bad)
    counts["stations"] = len(seen)
    return counts


def probe(fragment, span, code, final):
    # Bound probes to the literal affected label. A different occurrence of the
    # same number in another instruction must not receive credit.
    group = [m for m in multi.GROUP.finditer(fragment) if m.span("ids") == span]
    narrow = [m for m in closures.LIFT.finditer(fragment) if m.span("unit") == span]
    adjacent = any(multi.FAULT.match(fragment[m.end():]) for m in group)
    adjacent |= any(closures.IT_PRE.search(fragment[:m.start()]) or
                    closures.IT_TAIL.match(fragment[m.end():]) for m in narrow if m["it"])
    return dict(group=bool(group), closure_label=bool(narrow), adjacent_fault=adjacent,
                candidate=code in validation.coverage.candidates(fragment), affected=code in final)


def draft_result(text, code):
    result = inspect(text, f"Use lift {code}.")
    prose = result["prose"]
    if prose is None:
        # Some instructions are reviewed by the direction comparison instead.
        directions = result.get("directions")
        return "unavailable", bool(directions and directions.get("hold"))
    if prose["draft"] != [code] or prose["blocked"] not in ([], [code]):
        raise ValueError("Different draft ID or unexpected warning")
    if prose["blocked"]:
        if not prose["hold"]:
            raise ValueError("Closure without hold")
        return "blocked", False
    return ("held" if prose["hold"] else "compared"), False


def experiment(cases, inputs):
    """Run the actual editor. No source equipment labels enter inspect()."""
    readings = scope.verify(cases, json.loads(scope.RESULTS.read_bytes()))
    result = {}
    for case, (key, text) in zip(cases, inputs, strict=True):
        if key != case["id"] or scope.field.p.audit.digest(text) != case["sha256"]:
            raise ValueError("Changed source")
        if case["event"] == "sar-20260320":
            match = HEADING.match(text)
            if not match:
                raise ValueError("Missing closure heading")
            fragments = [(match, match[0])]
            units = ["1", "2", "3"]
        elif case["group"] == "station-status":
            lines = text.splitlines()
            units = [PRINTED.match(line)[1] for line in lines]
            fragments = [(PRINTED.match(line), line) for line in lines if line.endswith(" Estado: Detenido")]
        else:
            continue
        if sorted(m[1] for m, _ in fragments) != case["affected"]:
            raise ValueError("Wrong set of affected labels")
        final = readings[key]["readings"]["current"]["affected"]
        drafts = {code: draft_result(text, code) for code in units}
        result[key] = dict(probes={m[1]: probe(part, m.span(1), m[1], final) for m, part in fragments},
                           drafts={k: comment for k, (comment, _) in drafts.items()},
                           direction_holds=[k for k, (_, held) in drafts.items() if held])
    return result


def constructions(lang, code, marked):
    """Controlled wording only. Inputs in the scorecard remain unchanged."""
    if lang not in ("es", "it"):
        raise ValueError("No controlled wording for this language")
    if lang == "es":
        label = "Ascensor " + ("N°" if marked else "") + code
        return {"board": label + " Estado: Detenido", "word": label + " detenido.",
                "sentence": label + " está fuera de servicio.", "open": label + " en funcionamiento."}
    label = "ascensore " + ("n. " if marked else "") + code
    return {"heading": "Chiusura dell’" + label, "adjective": label + " chiuso.",
            "sentence": "L’" + label + " è fuori servizio.", "open": "L’" + label + " è in funzione."}


def variants(cases):
    weights = scope.field.p.reader.load()
    observed = {}
    for row in cases:
        for code in row["affected"]:
            for marked in (True, False):
                for name, text in constructions(row["lang"], code, marked).items():
                    group = f"{row['lang']} {'marked' if marked else 'bare'} {name}"
                    counts = observed.setdefault(group, Counter())
                    counts["appearances"] += 1
                    for version, fn in scope.frozen.VERSIONS.items():
                        out = fn(text, weights)
                        ids = {x["id"] for x in out["affected"]}
                        counts[version] += int(code in ids)
                        counts[version + "_extra"] += len(ids - {code})
                        counts[version + "_passenger"] += len(set(out["model"]))
    return observed


def replay(cases, folder):
    raw = (folder / "ba-access54.json").read_bytes()
    if sha256(raw).hexdigest() != scope.FEED:
        raise ValueError("Wrong feed snapshot")
    inputs = list(scope.field.p.check.captured(folder, scope.FILENAME, cases))
    whole = (folder / "genoawhole-20261230.txt").read_text(encoding="utf-8")
    scope.check_sources(cases, inputs, raw, whole)
    return dict(stations=station_records(json.loads(raw)), review=experiment(cases, inputs))


def summarize(cases, saved):
    stations = saved["stations"]
    exposure = identity_report(stations)
    by_id = {"ba-" + str(s): {k: state for k, (_, state) in units.items()} for _, s, units in stations}
    if len(by_id) != len(stations):
        raise ValueError("Station ID needs a line key")
    outages = {k for k, units in by_id.items() if not all(units.values())}
    if outages != {r["id"] for r in cases if r["group"] == "station-status"}:
        raise ValueError("Outage set changed")
    labels = {row["id"]: row for row in cases if row["affected"]}
    if labels.keys() != saved["review"].keys():
        raise ValueError("Check complete evidence")
    probes, drafts = {}, {}
    for key, row in labels.items():
        lang, closed = row["lang"], set(row["affected"])
        review = saved["review"][key]
        if key in by_id:
            units = by_id[key]
            if {k for k, state in units.items() if not state} != closed:
                raise ValueError("Wrong station status")
        else:
            units = {"1", "2", "3"}
        if closed != review["probes"].keys() or set(units) != review["drafts"].keys():
            raise ValueError("Missing label or draft")
        for record in review["probes"].values():
            if set(record) != set(STEPS) or any(type(x) is not bool for x in record.values()):
                raise ValueError("Invalid probe")
            probes.setdefault(lang, Counter()).update(record)
        directions = review["direction_holds"]
        if len(directions) != len(set(directions)) or any(
                review["drafts"].get(code) != "unavailable" for code in directions):
            raise ValueError("Check fallback direction review")
        for code, result in review["drafts"].items():
            if result not in DRAFTS:
                raise ValueError("Unknown result")
            outcome = "direction_hold" if code in directions else result
            drafts.setdefault((lang, "closed" if code in closed else "other"), Counter())[outcome] += 1
    return exposure, probes, drafts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    args = cli.parse_args()
    if validation.reader_digest() != validation.READER:
        raise ValueError("Reader drift")
    cases = scope.locked()
    if args.captures:
        observed = replay(cases, args.captures)
        summarize(cases, observed)
        if observed != recorded():
            raise ValueError("Original experiment no longer reproduces")
    for item in summarize(cases, recorded()):
        print(item)
    for name, counts in sorted(variants(cases).items()):
        print(name, "baseline and frozen flagged / total", counts["before"], counts["current"], counts["appearances"],
              "extra IDs and passenger suggestions", sum(v for k, v in counts.items() if "_" in k))
