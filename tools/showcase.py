"""Build or check the guided offline demo. No deployment, network calls or video rendering."""
import argparse
import base64
import json
from html import escape
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import clock_audit, closure_edits, field_loss, number_edits, reach, replay, second_look, workload, where_lift
from tools import minute_review, shift_demo, shortlist, split_demo


def alternative():
    source = (ROOT / "docs/walkthrough.md").read_text(encoding="utf-8")
    headings = re.split(r"^## (.+)$", source.partition("## Optional 21-second")[0], flags=re.M)
    blocks = []
    for title, body in zip(headings[1::2], headings[2::2], strict=True):
        description = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body).strip()
        blocks.append(f"<h3>{escape(title)}</h3><p>{escape(description)}</p>")
    if len(blocks) != 15:
        raise ValueError("Check movie chapters against the text alternative.")
    return "".join(blocks)


def add_movie(html, movie):
    if movie[4:8] != b"ftyp" or b"moov" not in movie or b"mdat" not in movie:
        raise ValueError("Render the local walkthrough before packaging.")
    data = base64.b64encode(movie).decode("ascii")
    player = f"""
    <video id="film" aria-label="Silent walkthrough with on-screen text" controls
        playsinline preload="metadata" src="data:video/mp4;base64,{data}"></video>
    <details id="transcript"><summary>Read the walkthrough instead</summary>{alternative()}</details>"""
    style = """<style>
    #guide{width:900px;max-width:94vw}
    #film{width:100%;max-height:52vh;aspect-ratio:16/9;display:block;background:#f5f6f4;border-radius:10px}
    #transcript{margin:12px auto;font-size:15px;max-width:78ch}
    #transcript h3{margin:18px 0 2px}
    #transcript summary{color:#065ba7;font-weight:650}
    @media(max-width:500px){#guide{padding:14px}#guide h2{font-size:23px}}
    </style>"""
    html = html.replace("img-src data:;", "img-src data:; media-src data:;")
    if html.count('id="guideHead"') != 1 or 'id="recording"' not in html:
        raise ValueError("Expected the recorded desk and guide.")
    html = html.replace("</head>", style + "</head>")
    html = html.replace('<span aria-hidden="true">?</span> Quick tour',
                        '<span aria-hidden="true">▶</span> 76s tour')
    html = html.replace("share it.</h2>", "share it.</h2>" + player, 1)
    script = """<script>
    document.querySelector('#guide').addEventListener('close',()=>{
        document.querySelector('#film').pause();
    });
    </script>"""
    if html.count('id="film"') != 1 or "media-src data:" not in html:
        raise ValueError("Missing video.")
    return html.replace("</body>", script + "</body>")


def check_outcomes(study):
    """Keep the editor comparison tied to the actual draft lines and original timings."""
    workload.validate(study["workload"])
    impact = study["impact"]
    cases = impact["cases"]
    known = {(r["station"], r["id"]) for r in study["bulletins"]}
    all_lines = [(c["station"], i) for c in cases for i in c["methods"]["all"]]
    relevant = {i for c in cases for i in c["expected"]}
    ambiguous = set(impact["ambiguous"])
    if (len(cases) != 5 or set(all_lines) != known or len(all_lines) != len(known)
            or len(relevant) != impact["expected"] or not ambiguous <= relevant):
        raise ValueError("Check draft coverage")
    for mode in ("all", "number", "place", "revised", "simple"):
        ids = [i for c in cases for i in c["methods"][mode]]
        method = impact["methods"][mode]
        if (len(ids) != len(set(ids)) or len(ids) != method["lines"]
                or any(not set(c["methods"][mode] + c["expected"]) <= set(c["methods"]["all"])
                       for c in cases)):
            raise ValueError("Check shortlist membership")
        for label, gold in (("original", relevant), ("strict", relevant - ambiguous)):
            actual = method[label]
            if (actual["tp"], actual["fp"], actual["fn"]) != (
                    len(set(ids) & gold), len(set(ids) - gold), len(gold - set(ids))):
                raise ValueError("Check shortlist results")


def heading_example():
    """Derive the three views from the same locked revision. Exclude raw notice text."""
    rows = field_loss.saved_rows()
    [(ref, views)] = [(ref, result) for ref, result in rows
                      if (ref["id"], ref["modified"]) == (533160, 1698780226)]
    [unit] = ref["expected"]
    if unit != "858" or ref["affected"] != [unit]:
        raise ValueError("Check the two roles in the Tufts case")
    modes = {}
    for key in ("body", "heading", "original"):
        row = views[key]
        both = key == "original"
        reading = dict(passenger=[] if key == "heading" else [unit],
                       affected=[] if key == "body" else [unit], conflicts=[unit] if both else [])
        if row["current"] != reading or row["drafts"] != {unit: "held" if key == "body" else "blocked"}:
            raise ValueError("Check the recorded warning for " + key)
        total = field_loss.counts(rows, key, "current")
        modes[key] = dict(**reading, action=row["drafts"][unit],
                          warnings=total["desk"]["blocked"], links=total["passenger"]["correct"])
    facts = field_loss.facts()
    affected = sum(len(r["affected"]) for r, _ in rows)
    if (affected, facts["copy_revisions"], facts["lost_warnings"], facts["retained_links"]) != (121, 110, 96, 51):
        raise ValueError("Check heading denominators before release")
    return dict(alert=ref["id"], modified=ref["modified"], unit=unit,
                modes=modes, affected=affected, **facts)


def validate(html):
    """Fail closed if a cited observation, demo or comparison changes."""
    marker = '<script type="application/json" id="recording">'
    if html.count(marker) != 1 or "connect-src 'none'" not in html:
        raise ValueError("Check replay isolation and observations")
    data = json.loads(html.split(marker)[1].split("</script>")[0])
    study = data["research"]
    check_outcomes(study)
    shortlist.calculate(data)
    early, conflict, elapsed, update = data["observations"]["maverick"][:4]
    pair = study["busan"]["pairs"][0]
    scores = study["depth"]["follow"]["summary"]
    leads = conflict["additional_review"]
    checks = [
        early["status"] == "limited" and len(early["notices"]) == 1 and early["at"] == 1770372122,
        [s["connector"] for s in (early, conflict, elapsed, update)] == ["connected", "connected", "idle", "cached"],
        all([n["lift"] for n in s["notices"]] == ["965", "966"] and not s["links"]
            for s in (elapsed, update)),
        all(n["end"] < elapsed["at"] and n["certainty"] == "ESTIMATED" for n in elapsed["notices"]),
        all("shuttle" in n["text"] and "Wood Island" in n["text"] and
            elapsed["at"] < n["modified"] <= update["at"] for n in update["notices"]),
        conflict["status"] == "loop" and conflict["at"] == 1770372300,
        {(r["from"], r["to"]) for r in conflict["links"] if r["use"] == "exit"}
        == {("965", "966"), ("966", "965")},
        sorted(d["basis"] for d in conflict["drafts"] if d["action"] == "hold") == ["number", "place"],
        elapsed["at"] == 1770382800 and elapsed["status"] == "unknown",
        update["at"] == 1770390900 and update["status"] == "updated",
        all({d["id"] for d in point["drafts"] if d["action"] == "review"}
            == {d["id"] for d in conflict["drafts"] if d["action"] == "hold"}
            for point in (elapsed, update)),
        len(leads) == 1 and leads[0]["id"] == "m05" and leads[0]["rank"] == 3,
        any(d["id"] == "m05" and d["retrieval"]["position"] == 3 and d["action"] == "unchanged"
            for d in conflict["drafts"]),
        pair["station"] == "95" and pair["directions"][0]["rows"] == [1, 3],
        [r["cycle"] for r in pair["outcomes"]] == [False, True, False],
        scores["combined"]["complete"] == scores["matched"]["complete"] == scores["third"]["complete"] == 27,
        scores["matched"]["lines"] == scores["combined"]["lines"],
        scores["all"]["absent"] == 18,
        all(html.count('id="' + k + '"') == 1 for k in (
            "tryBusan", "tryShift", "tryArrival", "tryDepth", "shiftNorway", "labTab", "workspace")),
    ]
    if not all(checks):
        raise ValueError("The guided review is inconsistent with the current replay")
    return second_look.build(study), data


def arrival(folder):
    """Keep the text alternative and jump controls in sync with the captioned movie."""
    timed = (folder / "demo.en.srt").read_text(encoding="utf-8").strip().split("\n\n")
    cues = []
    end = 0

    def seconds(stamp):
        m, s, ms = re.fullmatch(r"00:([0-5]\d):([0-5]\d),(\d{3})", stamp).groups()
        return int(m) * 60 + int(s) + int(ms) / 1000

    for n, block in enumerate(timed, 1):
        number, span, text = block.split("\n", 2)
        start, stop = map(seconds, span.split(" --> "))
        if number != str(n) or not text.strip() or not end <= start < stop <= 90:
            raise ValueError("Check film caption sequence")
        cues.append((start, escape(" ".join(text.split()))))
        end = stop
    if len(cues) != 37 or end < 89:
        raise ValueError("Incomplete 90-second transcript")
    chapters = [(0, "The detour at Maverick"), (9, "Which direction would you pause?"),
                (24, "When the repair estimate expires"), (39, "The Boston replay"),
                (51, "Pinecone at Brook Lane"), (66, "A restart on the Fly.io Sprite"),
                (82, "Before riders do")]
    descriptions = [
        "At Maverick station in Boston, the directions lead from elevator 965 to 966 and back.",
        "The original heading for alert 695484 connects Lewis Courtyard to elevator 966. The agent flags the entrance and busway directions.",
        "At 07:02:24 both estimates expire. The first alert edit follows at 10:13:55, a gap of 3 hours, 11 minutes and 31 seconds.",
        "In 12,348 Boston alerts, updating the schedule reduces additional reminders from 1,243 to 885. The 28.8% reduction measures reminders. Staff time was unmeasured.",
        "The question asks for the elevators serving Brook Lane at fictional Elm station. Word search finds exit E14 and an unrelated outage at E16. Pinecone finds exit E14 and entrance E12. The comparison uses the first two results on familiar drafts and excludes 20 questions with no answer.",
        "The entrance poster and access helpline cite the Boston entrance line. The bus card and platform reminder have no link to it. The recorded test restarts the program on the same Sprite.",
        "The editor holds the entrance line for review. The QR code opens the one-minute Boston exercise.",
    ]
    lines = []
    for i, (start, name) in enumerate(chapters):
        stop = chapters[i+1][0] if i+1 < len(chapters) else 90
        words = " ".join(text for sec, text in cues if start <= sec < stop)
        lines.append(f'<button type="button" data-second="{start}"><time>{start//60}:{start%60:02}</time>'
                     f'{name}</button><p>{words}</p><p class="dlVisualNote"><strong>On screen</strong> · {escape(descriptions[i])}</p>')
    art = (ROOT / "docs" / "demo-poster.svg").read_text(encoding="utf-8").encode()
    return ((folder / "landing.html").read_text(encoding="utf-8")
            .replace("__POSTER__", "data:image/svg+xml;base64," + base64.b64encode(art).decode())
            .replace("__CHAPTERS__", "".join(lines)))


def build(movie=None):
    """Make a self-contained, read-only guided review from the current source."""
    html = replay.page()
    comparison, data = validate(html)
    folder = ROOT / "web"
    brief = (folder / "brief.html").read_text(encoding="utf-8")
    if movie is None:
        brief = arrival(folder) + brief
        html = html.replace("img-src data:;", "img-src data:; media-src 'self';")
        html = html.replace("</title>", '</title><meta name="description" content="Watch Detour Loop and try a Boston transit editor’s decision. Find a broken detour, check the alert and trace copied directions.">', 1)
    mark = html.split('<link rel="icon" href="', 1)[1].split('"', 1)[0]
    brief = brief.replace('src="/mark.svg"', f'src="{mark}"')
    css = "\n".join((folder / f).read_text(encoding="utf-8") for f in
                    ("brief.css", "outcomes.css", "decision.css", "locations.css", "shortlist.css", "minute.css",
                     "boston_shift.css", "split.css", "landing.css"))
    script = "\n".join((folder / f).read_text(encoding="utf-8") for f in
                       ("outcomes.js", "decision.js", "locations.js", "shortlist.js", "boston_shift.js",
                        "split.js", "minute.js", "landing.js", "brief.js"))
    # Keep the new field comparison separate from the verified Sprite replay.
    field = json.dumps(reach.public(), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    panel = '<script type="application/json" id="fieldAudit">' + field + '</script>'
    # Third-ranked local IDs and audited totals. Leave the recorded search order intact.
    extra = json.dumps(comparison, separators=(",", ":")).replace("<", r"\u003c")
    panel += '<script type="application/json" id="decisionAudit">' + extra + '</script>'
    comparisons = where_lift.demo()
    before, now = (comparisons["summary"][v] for v in ("before", "now"))
    if (now != dict(cases=14, changed=14, omitted=14, same=14, false_change=0)
            or before != dict(cases=14, changed=1, omitted=1, same=1, false_change=0)
            or len(comparisons["languages"]) != 9
            or any(not v["hold"] for row in comparisons["examples"] for v in row["drafts"].values())):
        raise ValueError("Check location review examples and hold totals before release")
    locations = json.dumps(comparisons, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    panel += '<script type="application/json" id="locationAudit">' + locations + '</script>'
    copy = json.dumps(number_edits.demo(), separators=(",", ":")).replace("<", r"\u003c")
    panel += '<script type="application/json" id="copyAudit">' + copy + '</script>'
    closure = closure_edits.demo()
    if (len(closure["rows"]) != 24
            or closure["summary"]["before"] != dict(caught=0, extra=0, drafts=48)
            or closure["summary"]["current"] != dict(caught=24, extra=0, drafts=48)
            or any(row["text"].count(row["unit"]) != 1 for row in closure["rows"])):
        raise ValueError("Check closure matches and control drafts before release")
    edits = json.dumps(closure, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    panel += '<script type="application/json" id="closureAudit">' + edits + '</script>'
    heading = json.dumps(heading_example(), separators=(",", ":"))
    panel += '<script type="application/json" id="headingAudit">' + heading + '</script>'
    clock = json.dumps(clock_audit.demo(clock_audit.verified_data()), separators=(",", ":"))
    panel += '<script type="application/json" id="clockAudit">' + clock + '</script>'
    minute = json.dumps(minute_review.build(data, json.loads(clock)), separators=(",", ":"))
    panel += '<script type="application/json" id="minuteAudit">' + minute + '</script>'
    split = json.dumps(split_demo.build(), separators=(",", ":")).replace("<", r"\u003c")
    panel += '<script type="application/json" id="splitAudit">' + split + '</script>'
    shift = json.dumps(shift_demo.build(data), separators=(",", ":")).replace("<", r"\u003c")
    panel += '<script type="application/json" id="shiftAudit">' + shift + '</script>'
    search = json.dumps(shortlist.calculate(), separators=(",", ":")).replace("<", r"\u003c")
    panel += '<script type="application/json" id="shortlistAudit">' + search + '</script>'
    html = html.replace("</head>", "<style>" + css + "</style></head>", 1)
    html = html.replace("<body>", "<body>" + brief + '<div id="fullDesk" hidden>', 1)
    html = html.replace('<script type="application/json" id="recording">',
                        '</div><script type="application/json" id="recording">', 1)
    html = html.replace("</body>", panel + "<script>" + script + "</script></body>", 1)
    if movie is not None:
        html = add_movie(html, movie)
    if ('src="/' in html or 'href="/' in html or 'id="fullDesk"' not in html
            or 'id="walkStage"' not in html or 'id="walkAnnouncement"' not in html):
        raise ValueError("Check the guided desk or external dependencies")
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-film", action="store_true", help="Embed the existing optional local film")
    parser.add_argument("--check", action="store_true", help="Verify an existing file without overwriting it")
    args = parser.parse_args()
    out = ROOT / "artifacts"
    page = build((out / "Detour-Loop.mp4").read_bytes() if args.with_film else None)
    path = out / ("Detour-Loop-with-film.html" if args.with_film else "Detour-Loop-showcase.html")
    if args.check:
        if not path.is_file() or path.read_bytes() != page.encode("utf-8"):
            raise SystemExit("Missing or stale showcase. Rebuild before sharing.")
    else:
        out.mkdir(exist_ok=True)
        path.write_text(page, encoding="utf-8", newline="\n")
    print("Verified current guided review, recorded Sprite observations and offline exercises.", path.name)


if __name__ == "__main__":
    main()
