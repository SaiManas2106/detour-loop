"""Extend exclusions without using any held-out answers to select a threshold."""
from tools import coverage_eval as last
from tools.coverage_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require

UNUSED = {
    "casco": "https://www.cascobaylines.com/about-us/frequently-asked-questions/",
    "beaver": "https://www.bibco.com/know-before-you-go/frequently-asked-questions/",
    "berk": "https://www.berkshiretrains.org/tickets",
    "iscoot": "https://iscoot.net/faq/",
    "cape": "https://www.cmlf.com/frequently-asked-questions/",
    "pen": "https://www.penrithminibus.com.au/faq/",
    "ark": "https://www.amrailroad.com/resources/faqs",
    "zebra": "https://zebraxpress.com.au/faqs/"
}


def known_sites():
    return prior() | domains(last.SITES) | domains(UNUSED)


def archive(folder):
    seen = older(folder)
    pages, _ = last.locked()
    for site, batch in pages["panel"].items():
        for (q, _), row in zip(last.restore(site, batch, folder), batch["rows"], strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    require((len(seen.normalized), len(seen.bags)) == (2426, 1772), "Exclusion list changed")
    return seen
