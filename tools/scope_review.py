"""Replay real conditional instructions and station status controls without changing the model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import street_review as street

field, frozen, cabins = street.field, street.frozen, street.cabins
LABELS = street.LABELS.with_name("scope-labels.json")
RESULTS = LABELS.with_name("scope-readings.json")
FILENAME = "scope-20261230.json"
LOCK = "b6b3580d3939ff576a0c65642b4ab1112ded37079307e084317f229c724893d2"
FULL = "66e28ea0118d7e7cb5602007f8c0e0b85f92aecfccb10ae5d4fa1a1b4ccb59ae"
FEED = "6f582f370e9b2fa6273f84a79da57f558f568536ee29ebecd11d2510915d4fca"


def locked():
    if sha256(LABELS.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != LOCK:
        raise ValueError("Check references against a1a586d")
    cases = field.w.screen(LABELS, (), unique_issuers=False)
    history, patterns = field.gate.History(), set()
    for ref in frozen.locked() + cabins.locked() + street.locked():
        history.add(ref)
        patterns.add(ref["pattern"])
    for row in cases:
        additional = set(history.screen(row)["review"]) - set(row["review"])
        if additional or row["pattern"] in patterns:
            raise ValueError("New overlap with an intervening packet")
        patterns.add(row["pattern"])
    return cases


def group(row):
    if row["group"] == "station-status":
        return "Buenos Aires station boards"
    if row["event"] == "sar-20260320":
        return "Genoa sections"
    return "scope / " + field.group(row)


def boards(lines):
    """Preserve feed order and the operator's two status labels, one block per station."""
    for line in lines:
        for station in line["estaciones"]:
            lifts = [r for r in station["accesos"] if re.search("ascensor|elevador", r["descripcion"], re.I)]
            if any(type(r["funcionando"]) is not bool for r in lifts):
                raise ValueError("Missing lift status")
            if not any(r["funcionando"] is False for r in lifts):
                continue
            lines_out = []
            for row in lifts:
                state = "Funcionando" if row["funcionando"] else "Detenido"
                lines_out.append(" ".join(row["descripcion"].split()) + " Estado: " + state)
            yield "ba-" + str(station["idEstacion"]), "\n".join(lines_out)


def prior(folder):
    archive = street.prior(folder)
    archive.update(s for _, s in field.p.check.captured(folder, street.FILENAME, street.locked()))
    if len(archive) != 1587:
        raise ValueError("Incomplete history")
    return archive


def check_sources(cases, inputs, feed, whole):
    if sha256(feed).hexdigest() != FEED or field.p.audit.digest(whole) != FULL:
        raise ValueError("Wrong original snapshot")
    if list(boards(json.loads(feed))) != inputs[5:]:
        raise ValueError("Check all outage stations in feed order")
    marker = "Chiusura dell’ascensore n. "
    if [marker + s.strip() for s in whole.split(marker)[1:]] != [text for _, text in inputs[:3]]:
        raise ValueError("Check boundaries against complete article")
    for row, (_, text) in zip(cases[5:], inputs[5:], strict=True):
        ids = {}
        for line in text.splitlines():
            match = re.fullmatch(r"Ascensor N°\s*(\d+)\b.* Estado: (Detenido|Funcionando)", line)
            if not match or match[1] in ids:
                raise ValueError("Ambiguous station status")
            ids[match[1]] = match[2]
        if sorted(k for k, s in ids.items() if s == "Detenido") != row["affected"] or row["expected"]:
            raise ValueError("Check station labels against snapshot")


def replay(cases, folder):
    history = prior(folder)
    inputs = list(field.p.check.captured(folder, FILENAME, cases))
    whole = (folder / "genoawhole-20261230.txt").read_text(encoding="utf-8")
    check_sources(cases, inputs, (folder / "ba-access54.json").read_bytes(), whole)
    if field.w.overlap([("article", whole)], history):
        raise ValueError("Prior article")
    readings = street.replay(cases, inputs, history)
    weights = field.p.reader.load()
    full = {v: field.w.extract(whole, fn(whole, weights)) for v, fn in frozen.VERSIONS.items()}
    return dict(sections=readings, article=dict(digest=FULL, length=len(whole), readings=full))


def check_item(item, digest):
    if item["digest"] != digest or item["readings"].keys() != frozen.VERSIONS.keys():
        raise ValueError("Wrong source or version")
    for out in item["readings"].values():
        for role in ("passenger", "affected"):
            if not isinstance(out[role], list) or out[role] != sorted(set(out[role])):
                raise ValueError("Repeated or unordered IDs")
        if any(not 0 <= a < b <= item["length"] for a, b in out["highlights"] + out["places"]):
            raise ValueError("Invalid source offsets")


def verify(cases, data):
    rows = data["sections"]
    if list(rows) != [r["id"] for r in cases]:
        raise ValueError("Changed source order")
    check_item(data["article"], FULL)
    for row in cases:
        check_item(rows[row["id"]], row["sha256"])
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    cases = locked()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    if args.captures:
        observed = replay(cases, args.captures)
        verify(cases, observed)
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(observed, f, indent=2)
                f.write("\n")
        if observed != json.loads(RESULTS.read_bytes()):
            raise ValueError("Archived readings changed")
    data = json.loads(RESULTS.read_bytes())
    rows = verify(cases, data)
    for key, item in [*rows.items(), ("full article", data["article"])]:
        print(key, [(out["passenger"], out["affected"]) for out in item["readings"].values()])
