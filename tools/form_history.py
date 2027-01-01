"""Extend exclusions without using any held-out answers to select a threshold."""
from tools import chain_eval as last
from tools.chain_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require

UNUSED = {
    "vanis": "https://www.vancouverislandwhalewatch.com/faq",
    "orca": "https://orcaspirit.com/faq/",
    "blue": "https://wildblueventure.com/frequently-asked-question/",
    "pult": "https://pulteneycruisers.com/faqs/",
    "card": "https://cardiffcruises.com/help-faqs/",
    "sea": "https://www.seabreezeadventures.ca/faq",
    "wav": "https://waverleyexcursions.co.uk/contact/faqs/",
    "eagle": "https://eaglewingtours.com/faq/"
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
    require((len(seen.normalized), len(seen.bags)) == (2556, 1902), "Exclusion list changed")
    return seen
