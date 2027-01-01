"""Extend exclusions without using any held-out answers to select a threshold."""
from tools import fact_eval as last
from tools.fact_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require

UNUSED = {
    "mid": "https://www.middlesex.ca/faq",
    "water": "https://watertaxi.com/frequently-asked-questions/",
    "trolley": "https://www.trolleytours.com/washington-dc/faqs",
    "albert": "https://stalbert.ca/city/transit/fares/regional/frequently-asked-questions/",
    "penn": "https://pa-trolley.org/faqs-and-policies/",
    "boston": "https://www.bostonwatertaxi.com/faq",
    "balt": "https://www.baltimorewatertaxi.com/faq",
    "oli": "https://olistrolley.com/faqs/",
    "quick": "https://quickairporttransfers.co.uk/faq",
    "fire": "https://fireislandwatertaxi.com/info/faq",
    "freep": "https://freeportwatertaxi.com/faqs/",
    "advent": "https://www.adventuresightseeing.com/faq/",
    "taxi": "https://airporttaxilinks.co.uk/pages/faq",
    "sf": "https://www.sfwatertaxi.net/faq/",
    "falk": "https://www.falkirktaxi.co.uk/faq/"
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
    require((len(seen.normalized), len(seen.bags)) == (2723, 2069), "Exclusion list changed")
    return seen
