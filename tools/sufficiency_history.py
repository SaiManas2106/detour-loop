"""Extend exclusions without using any held-out answers to select a threshold."""
import json
from tools import conflict_eval as last
from tools.conflict_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require


def known_sites():
    omitted = {url: url for url, _ in json.loads(last.PANEL.read_bytes())['search']}
    return prior() | domains(omitted) | domains(last.SITES)


def archive(folder):
    seen = older(folder)
    pages, _ = last.locked()
    for site, batch in pages["panel"].items():
        for (q, _), row in zip(last.restore(site, batch, folder), batch["rows"], strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    require((len(seen.normalized), len(seen.bags)) == (2793, 2139), "Exclusion list changed")
    return seen
