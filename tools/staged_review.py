"""Reproduce the staged workload comparison and build a private offline reading desk."""
import argparse
from base64 import b64encode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import followup, review_depth, wide_eval

OUT = ROOT / "artifacts" / "Evidence-desk.html"
SIZES = {"test": 40, "follow": 45}


def simulate(order, expected, policy="pairs"):
    """Only the stopping decision consults the references. Ranking has already finished."""
    truth = set(expected)
    if (policy not in {"pairs", "rest", "first", "full"} or len(order) < 2 or
            len(order) != len(set(order)) or len(truth) != len(expected)):
        raise ValueError("Check ranking, policy or labels")
    shown = len(order) if policy == "full" else 2
    actions = 0
    while policy != "first" and shown < len(order) and (not truth or truth.difference(order[:shown])):
        shown = min(shown + 2, len(order)) if policy == "pairs" else len(order)
        actions += 1
    seen = truth.intersection(order[:shown])
    return Counter(lines=shown, expansions=actions, required=len(truth), found=len(seen),
                   complete=int(bool(truth) and seen == truth), incomplete=int(seen != truth),
                   absent=int(not truth), absence_lines=0 if truth else shown)


def tasks(split, pools):
    history = review_depth.replay(split)
    questions = wide_eval.load("test")[1] if split == "test" else followup.prompts()[0]
    rows = []
    for q, old in zip(questions, history["cases"], strict=True):
        docs = pools[q["station"]][0]
        pine = old["choices"]["all"]
        word = [r["id"] for r in wide_eval.bm25(q["query"], docs)]
        if (q["id"] != old["id"] or q["expected"] != old["expected"] or
                any(len(a) != 12 or set(a) != set(docs) for a in (pine, word)) or
                any(d["station"] != q["station"] for d in docs.values()) or set(q["expected"])-set(docs)):
            raise ValueError("Crossed station, missing draft or changed reference")
        rows.append(dict(id=q["id"], station=q["station"], question=q["query"], reason=q["reason"],
                         expected=q["expected"], order=dict(pine=pine, word=word, source=list(docs))))
    if len({r["id"] for r in rows}) != len(rows) or len(rows) != SIZES[split]:
        raise ValueError("Check question coverage")
    return rows


def summarize(rows):
    totals = {}
    for method in ("pine", "word", "source"):
        by_method = totals[method] = {}
        for policy in ("first", "pairs", "rest", "full"):
            total = Counter()
            for r in rows:
                total.update(simulate(r["order"][method], r["expected"], policy))
            by_method[policy] = dict(total)
        # Preserve the original relative order after withdrawing one reference.
        # Never count this as a fresh query to either service.
        removed = Counter()
        for r in rows:
            for key in r["expected"]:
                left = [k for k in r["order"][method] if k != key]
                result = simulate(left, r["expected"])
                if result["complete"] or result["lines"] != len(left) or result["found"] != len(r["expected"])-1:
                    raise ValueError("An incomplete draft was counted as sufficient")
                removed.update(result)
        by_method["withdrawals"] = dict(removed)
    return totals


def build():
    pools, _ = followup.groups()
    sets = {s: tasks(s, pools) for s in SIZES}
    if len({r["id"] for batch in sets.values() for r in batch}) != sum(SIZES.values()):
        raise ValueError("Question identity crossed two batches")
    return dict(docs={k: v["text"] for pool, _ in pools.values() for k, v in pool.items()},
                sets=sets, summary={s: summarize(rows) for s, rows in sets.items()})


def page(data, portable=False):
    folder = ROOT / "web"
    text = (folder / "evidence.html").read_text(encoding="utf-8")
    if portable:
        mark = b64encode((folder / "mark.svg").read_bytes()).decode()
        text = text.replace('src="/mark.svg"', 'src="data:image/svg+xml;base64,' + mark + '"')
        text = text.replace('<a href="/">← Private desk</a>', '<span>Offline copy</span>')
        rules = ["default-src 'none'", "connect-src 'none'", "form-action 'none'", "img-src data:", "base-uri 'none'"]
        for file, target, tag, directive in (
                ("evidence.css", '<link rel="stylesheet" href="/evidence.css">', "style", "style-src"),
                ("evidence.js", '<script src="/evidence.js"></script>', "script", "script-src")):
            payload = (folder / file).read_text(encoding="utf-8")
            token = b64encode(sha256(payload.encode()).digest()).decode()
            rules.append(f"{directive} 'sha256-{token}'")
            text = text.replace(target, f"<{tag}>{payload}</{tag}>")
        text = text.replace("<!--policy-->", '<meta http-equiv="Content-Security-Policy" content="' +
                            "; ".join(rules) + '">')
    return text.replace("<!--examples-->", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--scores", action="store_true")
    args = parser.parse_args()
    data = build()
    for group, scores in data["summary"].items():
        for name, result in scores.items():
            print(group, name, "first", result["first"]["incomplete"], "incomplete",
                  "pairs", result["pairs"]["lines"], "in", result["pairs"]["expansions"], "expansions",
                  "rest", result["rest"]["lines"], "in", result["rest"]["expansions"], "expansions",
                  "full", result["full"]["lines"], "withdrawals", result["withdrawals"]["incomplete"])
    if args.scores:
        return
    content = page(data, portable=True)
    if args.check:
        if not OUT.exists() or OUT.read_bytes() != content:
            raise ValueError("Rebuild the local evidence desk")
    else:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_bytes(content)
    print("85 fictional questions verified. Counts assume perfect gap recognition.")


if __name__ == "__main__":
    main()
