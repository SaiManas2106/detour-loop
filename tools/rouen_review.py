"""Replay the Rouen holdout. The private text and optional feed captures stay local."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import shift_feeds as feeds, shuttle_review as previous

nv = previous.nv
LABELS = feeds.INDEX.with_name("rouen-labels.json")
READINGS = LABELS.with_name("rouen-readings.json")
LOCK = "b1f9e04a969955219f951025045cd8076f36c2290096086dd74576daa93cd0c7"
ALIASES = ("Astuce", "Réseau Astuce", "Reseau Astuce", "TCAR", "Transdev Rouen",
           "Métropole Rouen Normandie", "Metropole Rouen Normandie", "Rouen",
           "Transports en commun de l'agglomération rouennaise", "My Astuce")


def locked():
    raw = LABELS.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != LOCK:
        raise ValueError("Check labels against 4798ca1")
    return json.loads(raw)


def inputs(folder, verify_feed=False):
    base = folder / "shift60"
    texts = json.loads((base / "rouen-rendered.json").read_bytes())
    if verify_feed:
        counts = feeds.audit(folder)
        if counts != json.loads(feeds.INDEX.read_bytes()):
            raise ValueError("Check the original ten downloads")
        _, selected = feeds.screen(feeds.SOURCE, (base / (feeds.SOURCE + ".pb")).read_bytes())
        raw = []
        for key, variants in selected.items():
            if key == "actu:674":
                continue
            body, = variants
            raw.append(["rouen-" + key.removeprefix("alert:"), feeds.passage(body)])
        if texts != raw:
            raise ValueError("Rendered pages and archived feed differ")
    return texts


def replay(folder, verify_feed=False):
    cases = locked()
    previous.check_history(cases, LABELS, READINGS, ALIASES)
    history = previous.previous_passages(folder)
    for (key, text), ref in zip(previous.sources(folder), previous.locked(), strict=True):
        if ref["id"] != key or nv.field.p.audit.digest(text) != ref["sha256"]:
            raise ValueError("Changed Charlotte source")
        history.add(text)
    if len(history) != 2894:
        raise ValueError("Check history before Rouen")
    return nv.scope.street.replay(cases, inputs(folder, verify_feed), history)


def extend(panel, packet=None):
    if packet is None:
        packet = json.loads(READINGS.read_bytes())
    return previous.append_cases(panel, locked(), packet)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path, help="Recheck the raw alert feeds and original wording")
    cli.add_argument("--record", action="store_true", help="Save the first predictions once")
    args = cli.parse_args()
    if args.record and (not args.captures or READINGS.exists()):
        cli.error("Recording requires original feeds and no prior readings")
    if args.captures:
        packet = replay(args.captures, verify_feed=True)
        if args.record:
            with READINGS.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(packet, out, indent=2)
                out.write("\n")
        if packet != json.loads(READINGS.read_bytes()):
            raise ValueError("Different Rouen readings")
    nv.show("Rouen", extend([]), primary=True)
    for key, rows in nv.checks(extend(previous.extend(nv.entries()))).items():
        nv.show(key, rows, primary=True)


if __name__ == "__main__":
    main()
