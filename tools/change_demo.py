"""Build the read-only revision exercise from locked results, never from user input."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import change_audit as audit

EXAMPLES = ROOT / "data" / "relations" / "change-examples.json"
OUT = ROOT / "artifacts" / "Revision-review.html"


def build():
    rows = audit.saved()
    updates = audit.update
    porter = updates.validate(updates.checked(updates.LABELS, updates.LOCK),
                              updates.checked(updates.RESULTS, updates.RESULT_LOCK))
    pairs = []
    for alert, station, source in ((522207, "JFK/UMass", rows), (684720, "Porter", porter),
                                   (521869, "Shawmut", rows), (551762, "Haymarket", rows)):
        versions = [item for item in source if item[0]["id"] == alert][-2:]
        frames = [audit.frame(dict(ref, facility=ref.get("facility", "same record")), out) for ref, out in versions]
        readings = audit.revision_check.timeline(frames)
        # Reference differences only appear after the exercise. Predictions never receive labels.
        gaps = []
        for i, (ref, out) in enumerate(versions):
            for role, field in (("affected", "affected"), ("passenger", "expected")):
                for code in sorted(set(ref[field]) - set(out["current"][role])):
                    gaps.append(dict(version=i + 1, role=role, code=code))
        pairs.append(dict(alert=alert, station=station, readings=readings, gaps=gaps))
    if not (pairs[0]["readings"][1]["conflicts"] == ["831"]
            and pairs[1]["readings"][1]["affected"]["check"] == {"983": 0}
            and pairs[2]["readings"][1]["reset"]
            and pairs[3]["gaps"] == [dict(version=1, role="passenger", code="904")]):
        raise ValueError("Check revision examples")
    counts, roles = audit.transitions(rows)
    return dict(pairs=pairs, facts=dict(versions=len(rows), alerts=len({r["id"] for r, _ in rows}),
                changes=counts["pairs"], resets=counts["identity"], questions=counts["with_question"],
                identified=roles["passenger"]["removed_check"], removed=roles["passenger"]["removed"]))


def page(sample):
    root = ROOT / "web"
    html = (root / "changes.html").read_text(encoding="utf-8")
    a, b = html.split("<!--local-begin-->")
    html = a + b.split("<!--local-end-->")[1]
    mark = b64encode((root / "mark.svg").read_bytes()).decode()
    html = html.replace('src="/mark.svg"', 'src="data:image/svg+xml;base64,' + mark + '"')
    html = html.replace('<link rel="stylesheet" href="/changes.css">',
                        "<style>" + (root / "changes.css").read_text(encoding="utf-8") + "</style>")
    html = html.replace("<!--recorded-->", json.dumps(sample, separators=(",", ":")).replace("<", r"\u003c"))
    script = (root / "changes.js").read_text(encoding="utf-8")
    public = script.split("/*local-begin*/")[0].rstrip() + script.split("/*local-end*/")[1]
    html = html.replace('<script src="/changes.js"></script>', "<script>" + public + "</script>")
    html = html.replace('<!--policy-->', '''<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">''')
    if any(token in html for token in ('src="/', 'href="/', "<form", "<textarea", 'fetch(', '/api/')):
        raise ValueError("Check offline isolation")
    return html.encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    sample = build()
    if sample != json.loads(EXAMPLES.read_bytes()):
        raise ValueError("Check shipped reading examples")
    body = page(sample)
    if args.check:
        if not OUT.exists() or OUT.read_bytes() != body:
            raise SystemExit("Missing or stale revision exercise")
    else:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_bytes(body)
    print("Verified four recorded comparisons. Offline, no text entry or network access.")
