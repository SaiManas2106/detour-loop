"""Add the most recent test to the exclusion list for prospective studies."""
from tools import gap_eval
from tools.independent_panel import archive as earlier, choose, domains, known_sites as prior_sites, near, words
from tools.wording_panel import require


def known_sites():
    return prior_sites() | domains(gap_eval.SITES)


def archive(folder):
    seen = earlier(folder)
    pages, _ = gap_eval.locked()
    for site, batch in pages["panel"].items():
        pairs = gap_eval.restore(site, batch, folder)
        for (q, _), row in zip(pairs, batch["rows"], strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    require((len(seen.normalized), len(seen.bags)) == (2227, 1573), "Earlier questions changed")
    return seen
