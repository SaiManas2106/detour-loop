"""Exclude all earlier searches, including pages fetched beyond the last qualifying site."""
import json
from tools import sufficiency_eval as last
from tools.sufficiency_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require


def known_sites():
    pages = {url: url for url, _ in json.loads(last.PANEL.read_bytes())["search"]}
    return prior() | domains(pages)


def archive(folder):
    seen = older(folder)
    pages, _ = last.locked()
    for site, batch in pages["panel"].items():
        for (q, _), row in zip(last.restore(site, batch, folder), batch["rows"], strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    require((len(seen.normalized), len(seen.bags)) == (2871, 2217), "Exclusion list changed")
    return seen
