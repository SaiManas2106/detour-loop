"""Audit Pinecone channel selection separately from editor-confirmed dependencies."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from citation_search import rank
from citation_watch import ReviewBook
from tools import followup, second_look, wide_eval

CAPTURES = {"wide-test": "8f7ad648bb5bb694e04bd0e28f4e14b5f8cb3c95909e1bf42e28e8f666b091dc",
            "hold9": "0d3e2ba05d8f93b5decb7e116fa707094197c87dcf4255e72706ec6a9e566bf9"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def material():
    pools, _ = followup.groups()
    _, original, source = wide_eval.load("test")
    questions, references, hits, groups = {}, {}, {}, {}
    for batch, rows, pin in (("wide-test", original, wide_eval.INPUTS["test"]),
                             ("hold9", followup.prompts()[0], followup.INPUTS)):
        data = (ROOT / "data" / (batch + "-hits.json")).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(data).hexdigest() == CAPTURES[batch], "Changed ranking capture")
        recorded = json.loads(data)
        require(recorded["inputs_sha256"] == pin and (batch != "wide-test" or recorded["corpus"] == source)
                and {q["id"] for q in rows} == set(recorded["hits"]), "Capture and question mismatch")
        for q in rows:
            key = q["id"]
            require(key not in questions, "Question collision")
            questions[key] = {k: q[k] for k in ("station", "id", "query")}
            references[key] = q["expected"]
            hits[key] = recorded["hits"][key]
            groups[key] = batch
    require(len(questions) == 85 and len(pools) == 9, "Incomplete panels")
    return pools, questions, hits, references, groups


def candidates(question, pool, hits):
    r = rank(hits, pool)
    word = [i["id"] for i in wide_eval.bm25(question["query"], pool)]
    return dict(local=word[:2], text=list(r.text[:2]), meaning=list(r.meaning[:2]),
                hybrid=list(r.combined[:2]), ties=list(r.first_read), matched=word[:len(r.first_read)],
                three=list(r.combined[:3]), conditional=second_look.select(list(r.combined), word)["pCheck"])


def scores(pools, questions, hits, references, groups):
    # Finish all selections before consulting any relevance judgement.
    orders = {k: candidates(q, pools[q["station"]][0], hits[k]) for k, q in questions.items()}
    result = {}
    for group in (*CAPTURES, "all"):
        keys = [k for k in questions if group == "all" or groups[k] == group]
        methods = {}
        for method in next(iter(orders.values())):
            counts, won, lost, gained_lines, lost_lines = Counter(), [], [], [], []
            for key in keys:
                truth = set(references[key])
                shown = set(orders[key][method])
                base = set(orders[key]["hybrid"])
                require(len(shown) == len(orders[key][method]) and
                        truth <= set(pools[questions[key]["station"]][0]), "Invalid candidate set or references")
                counts.update(lines=len(shown), complete=int(bool(truth) and truth <= shown),
                              required=len(truth), found=len(truth & shown), supported=int(bool(truth)),
                              absent_lines=len(shown) if not truth else 0, questions=1)
                if truth <= shown and not truth <= base:
                    won.append(key)
                if truth <= base and not truth <= shown:
                    lost.append(key)
                gained_lines.extend((key, i) for i in sorted(truth & (shown - base)))
                lost_lines.extend((key, i) for i in sorted(truth & (base - shown)))
            methods[method] = dict(counts, won=won, lost=lost, added=gained_lines, missing=lost_lines)
        result[group] = methods
    return result, orders


def withdrawals(pools, questions, hits, references):
    """Simulate careful citation after reading everything. No guessed dependencies."""
    totals = Counter()
    with tempfile.TemporaryDirectory() as work:
        initial = Path(work) / "setup.sqlite"
        prior = {}
        with ReviewBook(initial, pools, questions, "recorded") as book:
            for k, lines in references.items():
                book.retrieve(k, lambda q, *_: hits[q["id"]])
                if lines:
                    book.cite(k, lines, book.view(k)["token"])
                prior[k] = book.view(k)
        for docs, _ in pools.values():
            for line in docs:
                affected = sorted(k for k, links in references.items() if line in links)
                path = Path(work) / (line + ".sqlite")
                shutil.copyfile(initial, path)
                with ReviewBook(path, pools, questions, "recorded") as book:
                    require(book.event("withdraw", line, 0, False) == affected, "Wrong dependency set")
                with ReviewBook(path, pools, questions, "recorded") as book:
                    require(book.event("withdraw", line, 0, False) == [], "Repeated reminder")
                    require(book.pending() == {k: [line] for k in affected}, "Lost state after restart")
                    for k in questions:
                        view = book.view(k)
                        require(line not in view["available"] and line not in view["first_read"], "Stale evidence")
                        if k not in affected:
                            require(all(view[f] == prior[k][f] for f in ("state", "revision", "cited")),
                                    "Unrelated decision changed")
                            continue
                        try:
                            book.cite(k, references[k], prior[k]["token"])
                        except ValueError as exc:
                            require(str(exc) == "Stale review", "Wrong failure")
                            totals["stale"] += 1
                        else:
                            raise ValueError("Stale citation accepted")
                    book.event("restore", line, 1, True)
                    require(book.pending() == {k: [] for k in affected}, "Restoration cleared an editor check")
                    totals.update(withdrawals=1, rechecks=len(affected), shared=int(len(affected) > 1),
                                  unlinked=int(not affected), unrelated=len(questions) - len(affected))
    return dict(totals)


def evaluate():
    data = material()
    per_batch, orders = scores(*data)
    return dict(results=per_batch, events=withdrawals(*data[:4])), orders


if __name__ == "__main__":
    report, _ = evaluate()
    print("Questions | method | complete | references | lines | on unsupported | gained/lost vs hybrid pair")
    for group, methods in report["results"].items():
        for name, row in methods.items():
            print(group, name, str(row["complete"])+"/"+str(row["supported"]),
                  str(row["found"])+"/"+str(row["required"]), row["lines"], row["absent_lines"],
                  ",".join(row["won"]) or "-", "/", ",".join(row["lost"]) or "-")
    print("Simulated editor citations", report["events"])
