"""Extend exclusions without using any held-out answers to select a threshold."""
from tools import policy_eval as last
from tools.policy_history import archive as older, known_sites as prior, domains, choose
from tools.wording_panel import require

UNUSED = {
    "ulster": "https://midulsterconcerttravel.com/frequently-asked-questions/",
    "steam": "https://www.steam-packet.com/frequently-asked-questions/passenger-assistance",
    "bc": "https://www.bctransit.com/ondemand/",
    "dublin": "https://www.dublinexpress.ie/faq",
    "rm": "https://www.rmwb.ca/programs-and-services/transit/frequently-asked-questions/",
    "aran": "https://arranmoreferry.com/arranmore-ferry-details-faqs/",
    "alder": "https://alderneyferryservices.co.uk/frequently-asked-question",
    "gig": "https://www.thegigbus.ie/faq/",
    "rtc": "https://www.rtcquebec.ca/en/customer-service/frequently-asked-questions"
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
    require((len(seen.normalized), len(seen.bags)) == (2486, 1832), "Exclusion list changed")
    return seen
