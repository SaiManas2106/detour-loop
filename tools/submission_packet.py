"""Make a local, copy-only draft from the checked private submission sheet."""
import argparse
from html import escape
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import entry_check as gate
from tools import judge_rehearsal

OUT = ROOT / "artifacts" / "Submission-ready.html"
DEMO = gate.SITE + "demo/"


def build(draft):
    fields = gate.check_draft(draft)
    rows = []
    for i, (name, value) in enumerate(fields.items()):
        title = {"Judge note": "Optional judge note", "Announcement": "Proposed public post"}.get(name, name)
        rows.append(f'<section><h2>{title}</h2><p id="field{i}">{escape(value)}</p>'
                    f'<button type="button" aria-label="Copy {title.lower()}" data-id="field{i}">Copy</button></section>')
    template = (ROOT / "web/submission.html").read_text(encoding="utf-8")
    page = template.replace("@DEMO@", DEMO).replace("@FORM@", gate.FORM).replace("@RULES@", gate.RULES)
    return page.replace("@BRIEFING@", gate.SITE + "briefing/").replace("@FIELDS@", "".join(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the draft with the existing local file")
    args = parser.parse_args()
    page = build((OUT.parent / "Submission-judge.md").read_text(encoding="utf-8")).encode()
    rehearsal = judge_rehearsal.build().encode()
    if args.check:
        gate.require(judge_rehearsal.OUTPUT.read_bytes() == rehearsal, "Refresh the linked rehearsal")
        gate.require(OUT.read_bytes() == page, "Regenerate the private packet after editing the sheet")
    else:
        judge_rehearsal.OUTPUT.write_bytes(rehearsal)
        OUT.write_bytes(page)
    print(OUT.name, "Private draft. Announcement and submission pending.")


if __name__ == "__main__":
    main()
