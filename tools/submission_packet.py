"""Build the local entry review, project-only preview and rehearsal. Nothing is sent."""
import argparse
from html import escape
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
    page = template.replace("@DEMO@", DEMO).replace("@FORM@", gate.FORM).replace("@RULES@", gate.RULES)
    return page.replace("@BRIEFING@", gate.SITE + "briefing/").replace("@FIELDS@", "".join(rows))


def exports(draft):
    fields = gate.check_draft(draft)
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
