"""Controlled substitutions, separate from the public questions. No cloud requests or model downloads."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import coverage_eval as base
from tools.wording_panel import require
from evidence_chain import recognize
from answer_form import evaluate

RECORD = ROOT / "data" / "form-practice.json"
# Each pair asks the same question twice. Both rivals are deliberately insufficient.
# The opening row is a known failure. These examples probe behavior, never generalization.
CASES = [
    ("Can we bring a stroller?", "Can we bring a pushchair?",
     "Only folded pushchairs are accepted on board.", "All coats must be stored.", "Contact us about stroller rentals."),
    ("Do the boats have restrooms?", "Do the boats have toilets?",
     "Our vessels are equipped with lavatories.", "Public toilets are near the pier.", "There is a shop on the boat."),
    ("Can I bring my bicycle?", "Can I bring my bike?",
     "Bikes are not permitted on the express.", "Rent a bike at our terminal.", "Call to ask about bicycle policies."),
    ("Is there Wi-Fi on board?", "Is wireless internet available on board?",
     "All coaches have wireless internet.", "The terminal has Wi-Fi.", "Contact us for onboard service information."),
    ("Can I take my baggage?", "Can I take my suitcase?",
     "Suitcases are allowed in the hold.", "Report lost luggage to the driver.", "Our lost property office is closed."),
    ("Are reservations required?", "Do I need to book?",
     "You may buy tickets on arrival.", "Visit our booking page.", "The website accepts card payments."),
    ("Do you sell food?", "Can I buy snacks?",
     "Snacks are sold in the buffet car.", "Feel free to bring your own food.", "A cafe is across the road."),
    ("Can I pay with cash?", "Can I pay with banknotes?",
     "The driver only accepts coins and paper money.", "The cash machine is at the station.", "Contact our payments team."),
    ("Is the lift working?", "Is the elevator in service?",
     "The passenger elevator is out of service.", "For lift updates call the office.", "Escalators are running."),
    ("Can I get a refund?", "Can I get my money back?",
     "Unused tickets can be reimbursed.", "Ask the ticket office about refunds.", "Date changes are available."),
]


def score(cpu=None, saved=None):
    rows = []
    for i, (first, second, *texts) in enumerate(CASES):
        pair = []
        for j, question in enumerate([first, second]):
            row = (base.numbers(question, texts, cpu) if cpu else
                   {k: saved[i][j][k] for k in base.FIELDS})
            for name, ids in (("answer", (0, 1)), ("gap", (1, 2))):
                def run(order):
                    keys = base.mapping(order)
                    lines = {k: texts[v] for k, v in keys.items()}
                    signals = base.select_values(row, keys)
                    return [keys.get(fn(question, lines, *signals).line) for fn in (recognize, evaluate)]
                row[name] = run(ids)
                require(row[name] == run(reversed(ids)), "Order dependence")
            pair.append(row)
        rows.append(pair)
    return rows


def tally(rows):
    for j, name in enumerate(("earlier", "experiment")):
        stats = Counter()
        for pair in rows:
            found = [r["answer"][j] == 0 for r in pair]
            stats.update(correct=sum(found), both_correct=int(all(found)),
                         wrong_line=sum(r["answer"][j] == 1 for r in pair),
                         gap_suggestions=sum(r["gap"][j] is not None for r in pair))
        print(name, dict(stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    require(not args.record or args.models and not RECORD.exists(), "Keep the original probe")
    saved = None if args.record else json.loads(RECORD.read_bytes())
    rows = score(base.Cpu(args.models) if args.models else None, saved)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(rows, out, indent=1)
            out.write("\n")
    else:
        require(rows == saved, "Practice replay differs")
    tally(rows)
