"""Audit novelty against the full project, including guide and third-party data."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlparse

DATA = Path(__file__).resolve().parents[1]/"data"
# Previous sources identified by directory IDs or archived by a third party.
# This map is evaluation metadata only. The reader never sees it.
FAMILIES = (
    ("DSB","Danske Statsbaner","Danish State Railways"),
    ("Odakyu Electric Railway","Odakyu","小田急電鉄株式会社","小田急電鉄"),
    ("Seibu Railway","Seibu","西武鉄道株式会社","西武鉄道"),
    ("Sagami Railway","Sotetsu","Sotetsu Railway","Sagami Railway Co., Ltd.","相模鉄道株式会社","相模鉄道"),
    ("Kobe City Transportation Bureau","Kobe Municipal Subway","Kobe City Subway","神戸市交通局"),
    ("Metropolitano de Lisboa","Metro de Lisboa","Lisbon Metro","Metropolitano de Lisboa E.P.E."),
    ("Hangang Plus Plus","Hangang Plus","한강플플","J-Bug"),
    ("Regional Transportation District (Denver)","Denver RTD","RTD Denver"),
    ("Thameslink","Govia Thameslink Railway","GTR","Thameslink Railway","Govia Thameslink Railway Limited"),
    ("Taiwan Railway Corporation","Taiwan Railways Administration","Taiwan Railway","臺灣鐵路股份有限公司","國營臺灣鐵路股份有限公司"),
    ("Greater Anglia","Greater Anglia Railway"),
    ("Luas","TFI Luas","Dublin Luas"),
    ("Nankai","Nankai Electric Railway","南海電鉄"),
    ("Keio","Keio Corporation","Keio Railway","京王電鉄"),
    ("Taman Rasuna","Apartemen Taman Rasuna","Taman Rasuna Apartment"),
    ("AMT Genova","AMT Genoa","Azienda Mobilità e Trasporti Genova","AMT S.p.A. Genova"),
    ("Ichinoya","Ichinoya Parking","株式会社いちのや"),
    ("DMRC","Delhi Metro","Delhi Metro Rail Corporation","Delhi Metro Rail Corporation Limited"),
    ("Renfe","Renfe Viajeros","Renfe Cercanías"),
    ("SNCF","SNCF Voyageurs","Société nationale des chemins de fer français"),
    ("SEPTA","Southeastern Pennsylvania Transportation Authority"),
    ("BART","Bay Area Rapid Transit","San Francisco Bay Area Rapid Transit District"),
    ("ETS","Edmonton Transit Service","Edmonton Transit System"),
    ("MTA","NYCT","New York City Transit","MTA New York City Transit"),
    ("OC Transpo","OC Transpo (Otranspo indexed copy)","Ottawa-Carleton Regional Transit Commission"),
    ("STAR Rennes","STAR","Keolis Rennes"),
    ("Storstockholms Lokaltrafik","SL","AB Storstockholms Lokaltrafik","Region Stockholm SL"),
    ("Sound Transit","Sound Transit (ST Live archive)"),
    ("MBTA","Massachusetts Bay Transportation Authority"),
    ("MARTA","Metropolitan Atlanta Rapid Transit Authority"),
    ("Transport for London","TfL"),
    ("DSW21","Dortmunder Stadtwerke"),
    ("TCL","Transports en commun lyonnais (TCL)"),
    ("ATM","Azienda Trasporti Milanesi (ATM)"),
    ("DPP","Dopravní podnik hl. m. Prahy","Prague Public Transit Company"),
    ("Mitsui Outlet Park KLIA Sepang free shuttle bus","Mitsui Fudosan"),
)

# A source and the operator it describes are distinct fields. Treat a possible
# related business conservatively pending ownership review.
OWNERS = {"copy-03":"Delhi Metro Rail Corporation"}
OTHER = ("DMRC","MTA","Sound Transit","MBTA","MARTA","TfL","DPP")


def normalize(name):
    return re.sub(r"\W+","",unicodedata.normalize("NFKC",name).casefold())


ALIAS={normalize(name):normalize(family[0]) for family in FAMILIES for name in family}


def key(name):
    token=normalize(name)
    return ALIAS.get(token,token)


def host(url):
    addr=urlparse(url).hostname
    if not addr:
        return ""
    return addr.lower().removeprefix("www.")


def records(obj):
    if isinstance(obj,dict):
        yield obj
        for value in obj.values():
            if isinstance(value,(dict,list)):
                yield from records(value)
    elif isinstance(obj,list):
        for v in obj:
            yield from records(v)


class History:
    def __init__(self):
        self.operators={key(n) for n in OTHER}
        self.hosts={"delhimetrorail.com","mta.info","mbta.com","soundtransit.org","dpp.cz"}
        self.hashes=set()

    def add(self,r):
        for field in ("operator","issuer","agency","publisher"):
            if isinstance(r.get(field),str) and r[field]:
                self.operators.add(key(r[field]))
        for field in ("url","link","source","source_url"):
            u=r.get(field)
            if isinstance(u,str) and u.startswith(("https://","http://")) and host(u):
                self.hosts.add(host(u))
        for field in ("sha256","normalized"):
            if isinstance(r.get(field),str) and re.fullmatch("[a-f0-9]{64}",r[field]):
                self.hashes.add(r[field])

    def screen(self,r):
        owner=r.get("operator") or r["agency"]
        h=host(r["url"])
        reasons=[]
        if key(owner) in self.operators or key(r["agency"]) in self.operators:
            reasons.append("prior operator or possible affiliate")
        if not h:
            reasons.append("missing host")
        elif any(h==x or h.endswith("."+x) or x.endswith("."+h) for x in self.hosts):
            reasons.append("prior host")
        if r.get("sha256") in self.hashes or r.get("normalized") in self.hashes:
            reasons.append("repeated passage")
        if not key(owner) or not key(r["agency"]) or key(owner)!=key(r["agency"]):
            reasons.append("verify issuing operator")
        if r["group"]!="operator-outage":
            reasons.append("outside direct operator outages")
        return dict(id=r["id"],operator=owner,review=reasons,positive=bool(r["expected"]))


def history():
    prior=History()
    for path in sorted(DATA.glob("*.json")):
        # These rounds are replayed in order after the earlier evidence.
        if path.name.startswith(("copy-", "feed-", "swap-", "direction-", "steps-", "prose-", "assistance-")):
            continue
        for r in records(json.loads(path.read_bytes())):
            prior.add(r)
    return prior


def screen_batch(prior,batch):
    # A second template from the same previously unseen operator belongs to
    # its first batch. Evaluate the entire batch before updating exposure.
    screened=[]
    seen=set()
    for r in batch:
        result=prior.screen(r)
        # A passage can be identical to its own normalized form. Only compare
        # with earlier rows, including matches across the two fingerprint types.
        current=set()
        for tag in ("sha256","normalized"):
            if not isinstance(r.get(tag),str) or not re.fullmatch("[a-f0-9]{64}",r[tag]):
                result["review"].append("check "+tag)
            else:
                if r[tag] in seen and "repeated passage" not in result["review"]:
                    result["review"].append("repeated passage")
                current.add(r[tag])
        seen.update(current)
        screened.append(result)
    for r in batch:
        prior.add(r)
    return screened


def audit():
    prior=history()
    result=[]
    for labels,predictions in (("copy-sources","copy-first"),("copy-confirm","copy-confirm-first")):
        def read(name):
            return json.loads((DATA/(name+".json")).read_bytes())
        batch=[]
        for r,p in zip(read(labels),read(predictions),strict=True):
            if r["id"]!=p["id"]:
                raise ValueError("Source order mismatch")
            batch.append(dict(r,operator=OWNERS.get(r["id"],r["agency"]),normalized=p["normalized"]))
        result+=screen_batch(prior,batch)
    return prior,result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch",type=Path,help="Local JSON labels to screen after all locked rounds")
    args=parser.parse_args()
    prior,rows=audit()
    if args.batch:
        import sys
        sys.path.insert(0,str(DATA.parent))
        from tools import prose_audit
        prior,_=prose_audit.audit()
        screen_batch(prior,prose_audit.read("assistance-sources"))
        screen_batch(prior,prose_audit.read("assistance-transfer"))
        rows=screen_batch(prior,json.loads(args.batch.read_bytes()))
    for r in rows:
        print(r["id"],r["operator"],", ".join(r["review"]) or "check provenance manually")
    candidates=Counter(r["operator"] for r in rows if not r["review"] and r["positive"])
    print("Candidate positive operators pending review",len(candidates))


if __name__=="__main__":
    main()
