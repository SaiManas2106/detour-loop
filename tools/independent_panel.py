"""Separate future evaluation sites from the earlier archives and near-duplicate questions."""
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import absence_eval as prior
from tools.wording_panel import earlier, earlier_sites, phrases, panel, require, sample


def domains(sites):
    return {urlsplit(u).hostname.lower().removeprefix("www.") for u in sites.values()}


def known_sites():
    return earlier_sites() | set().union(*(domains(s.SITES) for s in (
        prior, prior.previous, prior.previous.previous)))


def words(question):
    return frozenset(re.findall(r"\w+", question.casefold()))


def near(tokens, others):
    """Jaccard >= 3/4. Comparisons are exact integer tests, including the boundary."""
    for other in others:
        if 4 * min(len(tokens), len(other)) < 3 * max(len(tokens), len(other)):
            continue
        overlap = len(tokens & other)
        if 7 * overlap >= 3 * (len(tokens) + len(other)):
            return True
    return False


class History:
    def __init__(self, normalized, grams, bags):
        self.normalized = normalized
        self.grams = grams
        self.bags = bags

    def append(self, question):
        self.grams.update(phrases(question))
        self.bags.append(words(question))


def archive(folder):
    normalized, grams, records = earlier(folder)
    seen = History(normalized, grams, [words(q) for q in sorted({r[1] for r in records})])
    for study in (prior.previous.previous, prior.previous, prior):
        pages, _ = study.locked()
        for site, batch in pages["panel"].items():
            for (q, _), row in zip(study.restore(site, batch, folder), batch["rows"], strict=True):
                seen.normalized.add(row["normalized"])
                seen.append(q)
    require((len(seen.normalized), len(seen.grams), len(seen.bags)) == (2116, 8110, 1462), "History changed")
    return seen


def choose(items, seen):
    """Preserve the same alternative pool. Drop near repeats before accepting a site. Do not top up."""
    batch, rows, more, _ = sample(items, seen.normalized, seen.grams)
    selected, keep, similar, local = [], [], [], []
    for row, (q, texts) in zip(batch["rows"], rows, strict=True):
        tokens = words(q)
        if near(tokens, seen.bags) or near(tokens, local):
            similar.append(row["position"])
            continue
        local.append(tokens)
        selected.append(row)
        keep.append((q, texts))
    focus = sum(row["group"] == "focus" for row in selected)
    batch.update(rows=selected, similar=similar, counts={"focus": focus, "control": len(keep)-focus})
    accepted = batch["pool"] >= 8 and len(keep) >= 5 and focus >= 2
    if accepted:
        seen.normalized.update(more)
        for q, _ in keep:
            seen.append(q)
    return batch, keep, accepted
