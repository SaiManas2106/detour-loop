"""Build the portable review queue from two pairs of recorded status reports."""
import argparse
from base64 import b64encode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import identity_audit

DATA = ROOT / "data" / "relations" / "board-followup.json"
OUT = ROOT / "artifacts" / "Lift-report-review.html"
SECOND = "03043f97efa40bcd4efb37996284fd47f55a109f41a920a9c4971b54dcaada8f"
LOCK = "c8a628ed15b65e107acc98e27473fc8456cf9bfa66a7b20a956478c7882df5f1"
PRINTED = re.compile(r"\s*Ascensor\s+(?:N°\s*)?([0-9]+)(?=\s|:|\(|$)", re.I)


def project(feed):
    """Audit the captured Emova schema. An equipment type flag alone includes moving walks."""
    places, rows, assets, printed = {}, [], set(), set()
    for line in feed:
        if line["fueraDeHorario"] is not False:
            raise ValueError("Check opening hours before interpreting flags")
        for station in line["estaciones"]:
            group = str(line["idLinea"]), str(station["idEstacion"])
            if group in places:
                raise ValueError("Repeated station")
            places[group] = [line["nombre"], station["nombre"]]
            for item in station["accesos"]:
                label = item["descripcion"]
                code = item["nombre"].strip()
                match = PRINTED.match(label)
                if not match:
                    if re.search("ascensor|elevador", label, re.I) or code.startswith("A"):
                        raise ValueError("Unresolved equipment type or number")
                    continue
                number = match[1]
                flag = item["funcionando"]
                if (type(flag) is not bool or not code or code == "-" or
                        (group, number) in printed or (group, code) in assets):
                    raise ValueError("Ambiguous equipment or status")
                printed.add((group, number))
                assets.add((group, code))
                rows.append(["Emova", *group, number, code, "listed" if flag else "stopped"])
    if len(places) != 85 or len(feed) != 6:
        raise ValueError("Check completeness of this historical capture")
    return rows, {"/".join(g): places[g] for g in sorted({tuple(r[1:3]) for r in rows})}


def capture(folder):
    pairs = []
    for name, digest in (("ba-access54.json", identity_audit.scope.FEED), ("ba-access59.json", SECOND)):
        source = (folder / name).read_bytes()
        if sha256(source).hexdigest() != digest:
            raise ValueError("Wrong saved report")
        pairs.append(project(json.loads(source)))
    first, second = pairs
    if first[1] != second[1]:
        raise ValueError("Check station labels before comparison")
    return dict(first=first[0], second=second[0], names=first[1],
                original=identity_audit.scope.FEED, followup=SECOND, retrieved="2026-12-30T22:02:00Z")


def locked():
    raw = DATA.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != LOCK:
        raise ValueError("Recorded status rows changed")
    return json.loads(raw)


def prague():
    board = json.loads((ROOT / "data" / "station-index.json").read_bytes())
    reports = {"direct": [], "indexed": []}
    names = {}
    for station in board["stations"]:
        line = "+".join(sorted({p.split("/")[-2].removeprefix("trasa-").upper()
                                for p in (station["path"], *station["also"])}))
        for unit in station["assets"]:
            if unit["type"] != "lift":
                continue
            names[line + "/" + station["slug"]] = ["Line " + line, station["name"]]
            for view, rows in reports.items():
                status = {"out": "stopped", "listed": "listed"}[unit[view]]
                rows.append(["DPP", line, station["slug"], unit["id"], "-", status])
    return dict(first=reports["direct"], second=reports["indexed"], names=names,
                original=board["direct_sha256"], followup=board["indexed_text_sha256"])


def proposals(pair):
    # All station/number keys in feed order, once per key. Preserve every report
    # row separately so a duplicated number can never be silently resolved.
    keys = dict.fromkeys(tuple(row[:4]) for group in ("first", "second") for row in pair[group])
    return [[*key, "Use lift " + key[-1] + "."] for key in keys]


def samples():
    pairs = {"ba": locked(), "prague": prague()}
    for pair in pairs.values():
        pair["refs"] = proposals(pair)
    return pairs


def facts(pair):
    """Independent counts from the two recorded sources. No language model input."""
    saved = identity_audit.recorded()
    before = [["Emova", str(line), str(station), number, code, "listed" if state else "stopped"]
              for line, station, units in saved["stations"] for number, (code, state) in units.items()]
    if before != pair["first"]:
        raise ValueError("The first report no longer reproduces the original board")
    prior = {tuple(r[:4]): r[4:] for r in pair["first"]}
    after = {tuple(r[:4]): r[4:] for r in pair["second"]}
    if (len(prior) != len(before) or len(after) != len(pair["second"]) or
            prior.keys() != after.keys() or any(prior[k][0] != after[k][0] for k in prior)):
        raise ValueError("Revisit scope before making a comparison")
    changes = Counter((prior[k][1], after[k][1]) for k in prior)
    positions = list(zip(pair["first"],pair["second"],strict=True))
    changed = {k for k in prior if prior[k][1] != after[k][1]}
    apparent = {tuple(a[:4]) for a,b in positions if a[5]!=b[5]}
    stopped = [k for k in prior if prior[k][1] == "stopped"]
    baseline = [saved["review"]["ba-" + k[2]]["drafts"][k[3]] for k in stopped]
    return dict(board_size=len(prior), board_first=len(stopped), board_old=baseline.count("blocked"),
                board_changed=len(changed), board_rows=len(apparent),
                board_extra=len(apparent-changed), board_missed=len(changed-apparent),
                board_moved=sum(a[:4]!=b[:4] for a,b in positions),
                board_stopped=changes["stopped", "stopped"], board_listed=changes["listed", "listed"])


def page(portable=False):
    folder = ROOT / "web"
    html = (folder / "board.html").read_text(encoding="utf-8")
    if portable:
        mark = b64encode((folder / "mark.svg").read_bytes()).decode()
        html = html.replace('"/mark.svg"', '"data:image/svg+xml;base64,' + mark + '"')
        html = html.replace('<a href="/">← Private desk</a>', '<span>Offline copy</span>')
        rules = ["default-src 'none'", "connect-src 'none'", "form-action 'none'", "img-src data:", "base-uri 'none'"]
        for tag, files in (("style", ["evidence.css", "board.css"]), ("script", ["board-match.js", "board.js"])):
            hashes = []
            for name in files:
                content = (folder / name).read_text(encoding="utf-8")
                hashes.append("'sha256-" + b64encode(sha256(content.encode()).digest()).decode() + "'")
                original = (f'<link rel="stylesheet" href="/{name}">' if tag == "style"
                            else f'<script src="/{name}"></script>')
                html = html.replace(original, f"<{tag}>{content}</{tag}>")
            rules.append(tag + "-src " + " ".join(hashes))
        html = html.replace("<!--policy-->", '<meta http-equiv="Content-Security-Policy" content="' +
                            "; ".join(rules) + '">')
    return html.replace("<!--data-->", json.dumps(samples(), separators=(",", ":")).replace("<", r"\u003c")).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, help="Verify private copies of both operator reports")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    pair = locked()
    if args.captures and capture(args.captures) != pair:
        raise ValueError("Projections differ from source")
    content = page(portable=True)
    if args.check:
        if OUT.read_bytes() != content:
            raise ValueError("Rebuild the offline copy")
    else:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_bytes(content)
    print("Recorded Emova comparison", facts(pair))


if __name__ == "__main__":
    main()
