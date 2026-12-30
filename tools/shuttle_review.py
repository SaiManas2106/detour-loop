"""Extend the frozen transfer check without changing the existing blind panel."""
import argparse
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import change_sources, numbered_validation as nv

LABELS = change_sources.FOLDER / "charlotte-labels.json"
READINGS = LABELS.with_name("charlotte-readings.json")
LOCK = "ce743c558bc1fea46ffc61fa85fe7e53e23beff1c5273bfe55f4665f11e75c9f"
ALIASES = ("CATS", "Charlotte Area Transit System", "LYNX Blue Line", "Charlotte",
           "City of Charlotte", "Charlotte Transit")


def locked():
    raw = LABELS.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != LOCK:
        raise ValueError("Check labels against b059710")
    return json.loads(raw)


def passage(page):
    # Both pages repeat teaser text in metadata. Use the actual article body.
    start = page.rindex("Both elevators are out of service")
    body = " ".join(html.unescape(re.sub("<[^>]+>", " ", page[start:])).split())
    end = "704.336.7433."
    return body[:body.index(end) + len(end)]


def check_history(cases, labels, readings, aliases):
    if nv.reader_digest() != nv.READER:
        raise ValueError("Reader changed before inference")
    gate = nv.field.gate
    history = gate.History()
    for path in gate.DATA.rglob("*.json"):
        if path not in (labels, readings):
            for item in gate.records(json.loads(path.read_bytes())):
                history.add(item)
    if (history.operators.intersection(map(gate.key, aliases)) or
            any(h["review"] for h in gate.screen_batch(history, cases)) or
            cases != nv.field.w.screen(labels, (), unique_issuers=False)):
        raise ValueError("Check for earlier operator or passage")


def previous_passages(folder):
    earlier = change_sources.earlier(folder)
    archive = json.loads((folder / change_sources.FILE).read_bytes())
    original = json.loads(change_sources.LABELS.read_bytes())
    for (_, _, head, text, _), ref in zip(archive, original, strict=True):
        body = head + "\n" + text
        if change_sources.lamp.digest(body) != ref["digest"]:
            raise ValueError("Prior source changed")
        earlier.add(body)
    if len(earlier) != 2892:
        raise ValueError("Reproduce the original history before checking novelty")
    return earlier


def sources(folder):
    return [(r["id"], passage((folder / (r["id"] + "-source58.html")).read_text(encoding="utf-8-sig")))
            for r in locked()]


def replay(folder):
    cases = locked()
    check_history(cases, LABELS, READINGS, ALIASES)
    return nv.scope.street.replay(cases, sources(folder), previous_passages(folder))


def extend(panel, packet=None):
    if packet is None:
        packet = json.loads(READINGS.read_bytes())
    return append_cases(panel, locked(), packet)


def append_cases(panel, cases, packet):
    nv.panel.valencia.verify(cases, packet)
    rows = list(panel)
    for ref in cases:
        if nv.field.group(ref) != "new operators":
            raise ValueError("Incorrect cohort")
        versions = packet[ref["id"]]["readings"]
        roles = [[ref["expected"], ref["affected"]]]
        for version in ("before", "current"):
            roles.append([versions[version][key] for key in ("passenger", "affected")])
        # Masking digits alone cannot group station-name substitutions.
        rows.append(nv.Entry(ref["sha256"], nv.field.gate.key(ref["agency"]), ref["family"], "primary", roles))
    if len({r.digest for r in rows}) != len(rows):
        raise ValueError("Repeated passage")
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true", help="write the first readings once")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Need original captures")
    if args.captures:
        packet = replay(args.captures)
        if args.record:
            with READINGS.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(packet, out, indent=2)
                out.write("\n")
        if packet != json.loads(READINGS.read_bytes()):
            raise ValueError("Changed first readings")
    nv.show("Charlotte", extend([]), primary=True)
    for key, rows in nv.checks(extend(nv.entries())).items():
        nv.show(key, rows, primary=True)


if __name__ == "__main__":
    main()
