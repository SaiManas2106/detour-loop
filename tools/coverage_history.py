"""Keep new operators and wording apart from earlier development data."""
from tools import single_eval as last
from tools.single_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require


def known_sites():
    return prior() | domains(last.SITES)


def archive(folder):
    seen = older(folder)
    pages, _ = last.locked()
    for site, batch in pages["panel"].items():
        for (q, _), row in zip(last.restore(site, batch, folder), batch["rows"], strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    require((len(seen.normalized), len(seen.bags)) == (2335, 1681), "Exclusion list changed")
    return seen
