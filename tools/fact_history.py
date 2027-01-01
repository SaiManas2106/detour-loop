"""Extend exclusions without using any held-out answers to select a threshold."""
from tools import form_eval as last
from tools.form_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require

UNUSED = {
    "flag": "https://flagshipsd.com/ferry-faqs",
    "vor": "https://vor.wales/frequently-asked-questions/",
    "pic": "https://www.picnictrain.com.au/frequentlyaskedquestions",
    "onex": "https://onexbus.com/onexbus-faq",
    "iw": "https://iwsteamrailway.co.uk/faqs/",
    "haines": "https://hainesskagwayfastferry.com/faqs/",
    "spa": "https://spavalleyrailway.co.uk/faqs/",
    "gold": "https://www.goldentours.com/faq",
    "rhdr": "https://www.rhdr.org.uk/frequently-asked-questions/",
    "fox": "https://foxfieldrailway.co.uk/faqs/",
    "rider": "https://www.riderexpress.ca/frequently-asked-questions",
    "shut": "https://shuttlehotel.co.uk/faqs",
    "bristol": "https://www.bristolairport.co.uk/to-and-from-the-airport/by-bus-and-coach/airport-flyer-faqs/",
    "airport": "https://theairportexpress.com/faq",
    "trav": "https://travlexshuttle.ca/faq/",
    "flex": "https://flexrydeshuttle.com/frequently/",
    "exp": "https://www.airportexpress.com/faqs/"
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
    require((len(seen.normalized), len(seen.bags)) == (2638, 1984), "Exclusion list changed")
    return seen
