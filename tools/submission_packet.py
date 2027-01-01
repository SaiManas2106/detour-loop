"""Build the local entry review, project-only preview and rehearsal. Nothing is sent."""
import argparse
from html import escape
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import entry_check as gate
from tools import judge_rehearsal

OUT = ROOT / "artifacts" / "Submission-ready.html"
PREVIEW = OUT.with_name("Entry-preview.html")
DRAFT = OUT.with_name("Submission-judge.md")
DEMO = gate.SITE + "demo/"

# Each action comes after its spoken cue. Keep this in sync with the private paper backup.
STORY = (
    (0, "Compare with Detour Loop",
     "Two Boston alerts send a rider from one broken elevator to the other and back. Which "
     "directions would you pause?"),
    (12, "Mark reviewed at 05:05",
     "Number search misses Lewis Courtyard. The alert connects it to the second elevator. "
     "My Fly Sprite used Pinecone to find a line about the platform’s east end."),
    (27, "Advance one second",
     "I’ve reviewed both lines. Neither alert has changed. Watch the clock."),
    (35, "See the 10:15 update",
     "Both estimates just expired. That doesn’t mean either elevator works. Detour Loop "
     "asks me to check again."),
    (45, "Verify counts",
     "The first edit came over three hours later. Compared with keeping every deadline, "
     "the replay avoided 358 obsolete reminders and kept every due check."),
    (60, "Minute complete",
     "Offer a second pass. Let the judge change the selection or trace the copies that use the entrance line."),
)


def spoken_table():
    rows = ["| Suggested pace | Select after speaking | Spoken cue |", "|---|---|---|"]
    for (start, action, line), (end, *_) in zip(STORY, STORY[1:]):
        rows.append(f"| {start}–{end} s | {action} | “{line}” |")
    return "\n".join(rows)


def preview(fields):
    """Include just the six project fields. No account data, post text or submission controls."""
    template = (ROOT / "web" / "entry-preview.html").read_text(encoding="utf-8")
    keys = {"AGENT": "Agent", "CONNECTOR": "Connector", "DESCRIPTION": "Description",
            "DEMO": "Demo", "CODE": "Code", "NOTE": "Judge note"}
    for token, name in keys.items():
        template = template.replace(f"@{token}@", escape(fields[name]))
    return template


def build(draft):
    fields = gate.check_draft(draft)
    rows = []
    for i, (name, value) in enumerate(fields.items()):
        title = {"Judge note": "Optional judge note", "Announcement": "Proposed post text",
                 "Demo": "Public demo URL", "Code": "Public repository URL"}.get(name, name)
        if name == "Judge note":
            rows.append('<div id="postSlot"><h2>Public post URL · Required</h2>'
                        '<p>No link yet. After approval, use the address of the published post that tags '
                        '@flydotio. The post text below is for the social platform only.</p></div>')
        rows.append(f'<section data-field="{escape(name)}"><h2>{title}</h2><p id="field{i}">{escape(value)}</p>'
                    f'<button type="button" aria-label="Copy {title.lower()}" data-id="field{i}">Copy</button></section>')
    template = (ROOT / "web" / "submission.html").read_text(encoding="utf-8")
    cues = json.dumps(STORY, ensure_ascii=False).replace("<", r"\u003c")
    template = template.replace("@CUES@", cues)
    page = template.replace("@DEMO@", DEMO).replace("@FORM@", gate.FORM).replace("@RULES@", gate.RULES)
    return page.replace("@BRIEFING@", gate.SITE + "briefing/").replace("@FIELDS@", "".join(rows))


def exports(draft):
    fields = gate.check_draft(draft)
    gate.require(spoken_table() in draft, "Reconcile the written walkthrough with the timed cues")
    return {OUT: build(draft).encode(), PREVIEW: preview(fields).encode(),
            judge_rehearsal.OUTPUT: judge_rehearsal.build().encode()}


def check_exports(draft):
    for path, data in exports(draft).items():
        gate.require(path.is_file() and path.read_bytes() == data,
                     f"Regenerate {path.name} with tools/submission_packet.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare all three current local files")
    args = parser.parse_args()
    draft = DRAFT.read_text(encoding="utf-8")
    if args.check:
        check_exports(draft)
    else:
        for path, data in exports(draft).items():
            path.write_bytes(data)
    print(OUT.name, PREVIEW.name, "Private drafts. Tagged post and submission pending.")


if __name__ == "__main__":
    main()
