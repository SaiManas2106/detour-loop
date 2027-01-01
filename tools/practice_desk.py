"""Practice fact-by-fact review on the recorded Pinecone results. No publishing or cloud access."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fact_desk import FactDesk
from tools.fact_desk_audit import FACTS, replay
from tools.fact_desk_reader import compare
from tools.fare_eval import pinned

PINS = {
    "data/fact-desk-readings.json": "01b2130b934e760d8bc35db83eef1e49aeb435ec7aacb605907d48fa5495c128"
}


def review(desk, parent, saved, choose=input, say=print):
    """Show the whole question alongside each fact. Enter always defers a decision."""
    ticket = desk.review(parent)
    docs = desk.pools[desk.questions[parent]["station"]][0]
    say(ticket["whole"]["query"])
    for row in ticket["facts"]:
        key = row["id"]
        say("\n" + row["query"])
        if row["state"] == "cited":
            for k in row["evidence"]:
                say("Keeping " + k + " / " + docs[k]["text"])
            continue
        if row["state"] == "recheck":
            say("Evidence changed. Check this fact again. No automatic substitution.")
        current = row["order"].get("meaning", [])
        if not current:
            say("No current candidates. Keep this fact open.")
            continue
        if row["state"] == "open" and key in saved and current[:2] == saved[key]["ids"]:
            result = compare(row["query"], {k: docs[k]["text"] for k in current[:2]}, saved=saved[key])
            decision = result["candidate"]
            if decision["line"]:
                say("Local suggestion / inspect " + decision["line"])
            elif decision["status"] == "ask":
                say("Local reader would ask for evidence. Check for an indirect answer.")
            else:
                say("Local reader is uncertain.")
        for k in current[:2]:
            say("  " + k + " / " + docs[k]["text"])
        while True:
            choice = choose("Enter an ID to cite, * for all lines, or Enter to defer > ").strip()
            if not choice:
                break
            if choice == "*":
                for k in current:
                    say("  " + k + " / " + docs[k]["text"])
            elif choice in current:
                desk.cite(key, [choice], row["token"])
                break
            else:
                say("Use a current line at this station.")
    result = desk.review(parent)
    say("\nReview status / " + result["status"])
    return result


def practice(parent, choose=input, say=print):
    pinned(PINS)
    saved = json.loads((ROOT / "data/fact-desk-readings.json").read_bytes())
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "edition"
        data = replay(path)
        # Two entrance tickets have scripted citations. One withdrawal affects both.
        entrance = parent in ("N49", "N53")
        say("Practice only. Fictional drafts. Decisions disappear when this session ends.")
        if entrance:
            with FactDesk(path, mode="recorded", **data) as desk:
                affected = desk.event("gone", "m01", 0, False)
                say("The shared entrance line m01 was withdrawn. Reopened " + ", ".join(affected))
                desk.event("back", "m01", 1, True)
                say("The line returned. Each use still needs an editor.")
        with FactDesk(path, mode="recorded", **data) as desk:
            review(desk, parent, saved, choose, say)
        with FactDesk(path, mode="recorded", **data) as desk:
            result = desk.review(parent)
            say("Saved citations after reopening the book")
            for f in result["facts"]:
                say("  " + f["id"] + " / " + (", ".join(f["evidence"]) or "no current citation"))
            if entrance:
                say("Still awaiting a fresh check / " + (", ".join(desk.pending()) or "none"))
            say("Nothing was published.")
            return result, desk.pending()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", choices=FACTS, default="N01", nargs="?")
    practice(parser.parse_args().question)
