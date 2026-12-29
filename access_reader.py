"""Add evidence for Italian passenger instructions without making a route decision."""
import re
import service_reader as previous

load=previous.load
contextualize=previous.contextualize
parse_ids=previous.parse_ids
compare_exits=previous.compare_exits

# Each reference must start with an equipment noun. Preserve printed digits.
UNIT=re.compile(r"\bascensor[ei]\s*(?:(?:n(?:umero|umeri|[.°º])?|#)\s*)?"
                r"(?P<group>[0-9]{1,6}(?:\s*(?:,|\be\b|\bo\b)\s*[0-9]{1,6})*)"
                r"(?![\w:/°º–—-]|\.\d|\s*[-–—/]\s*\d)",re.I)
COMMAND=re.compile(r"\b(?:utilizz(?:are|ando|ate)|us(?:are|ando|ate)|prend(?:ere|endo|ete)|"
                   r"servirsi di|tramite|attraverso)\s+(?:l['’]\s*|gli\s+|un\s+)?$",re.I)
ALTERNATIVE=re.compile(r"\b(?:oppure|o|e poi|poi)\s+(?:l['’]\s*|gli\s+)?$",re.I)
HEADING=re.compile(r"\b(?:dirett[ieo]\s+(?:ad?|verso)|(?:in\s+)?direzione|verso)\s+([^:\n]{1,70}):",re.I)
DOWN=re.compile(r"^\s*(?:(?:pertanto|quindi|temporaneamente|attualmente|sar[àa]|[èe]|sono|saranno)\s+)*"
                r"(?:fuori (?:uso|servizio)|guast[io]|chius[io]|indisponibil[ei]|"
                r"non\s+(?:(?:[èe]|sono|sar[àa]|saranno|più)\s+)*(?:utilizzabil[ei]|disponibil[ei]|funzionant[ei]))\b",re.I)
NON_UNIT=re.compile(r"^\s*(?:[-–—/]|a\s+\d+\b|(?:°|º|piano|ore)\b|"
                    r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b)",re.I)
BLOCK=re.compile(r"\b(?:non|senza|vietat[oa]|evita(?:te|re)?|impossibile|inaccessibil[ei]|"
                 r"chius[io]|guast[io]|indisponibil[ei]|se|qualora|manutenzione|fuori servizio)\b",re.I)
ONLY=re.compile(r"\b(?:utilizzabil[ei]|accessibil[ei]|riservat[io])\s+(?:solo|soltanto|esclusivamente)\b",re.I)
STAFF=re.compile(r"\b(?:richiedere|contattare|chiamare|rivolgersi)\b[^.!?\n]{0,80}"
                 r"\b(?:operator[ei]|personale|assistenza|addett[io])\b",re.I)
BREAK=re.compile(r"(?<!\bn)\.(?!\d)|[!?;\n]+",re.I)
CHOICE=re.compile(r"\b(?:oppure|o|alternativa)\b",re.I)


def segments(text):
    start=0
    for sep in BREAK.finditer(text):
        if start<sep.start():
            yield start,sep.start()
        start=sep.end()
    if start<len(text):
        yield start,len(text)


def read(text):
    links=[]
    down=[]
    routes=[]
    restricted=[]
    conditions=[]
    staff=[]
    previous_units=[]
    pending=[]
    for a,b in segments(text):
        clause=text[a:b]
        units=list(UNIT.finditer(clause))
        explicit_staff=STAFF.search(clause) and not re.search(r"\bnon\b",clause,re.I)
        # A following staff instruction must refer to the same units. Do not
        # borrow an earlier list from a different sentence, platform or service.
        if pending and explicit_staff and not units and re.search(r"\b(?:utilizzarli|utilizzarlo|usarli|usarlo|poterl[io] (?:usare|utilizzare))\b",clause,re.I):
            restricted.extend(pending)
        pending=[]
        if explicit_staff:
            staff.append([a,b])
        heading=HEADING.search(clause)
        path=[]
        linked=False
        for match in units:
            left=clause[:match.start()]
            right=clause[match.end():]
            group=match["group"]
            offset=a+match.start("group")
            items=[dict(id=m[0],span=[offset+m.start(),offset+m.end()]) for m in re.finditer("[0-9]+",group)]
            if DOWN.match(right) and not re.search(r"\b(?:se|qualora)\b",left,re.I):
                down.extend(items)
                continue
            command=COMMAND.search(left)
            if not command and not (linked and ALTERNATIVE.search(left)):
                continue
            # A fresh explicit instruction after a comma can follow an outage.
            # Do not let a previous negation bind to it, or bypass a condition.
            context=clause
            if command and "," in left and not re.search(r"\b(?:se|qualora)\b",left,re.I):
                context=clause[left.rindex(",")+1:]
            if BLOCK.search(context) or NON_UNIT.search(right):
                continue
            links.extend(items)
            linked=True
            if heading and heading.end()<=match.start() and len(items)==1:
                path.append(items[0]["id"])
        # Restrictions can follow in a separate clause after a semicolon.
        # Keep them distinct from unavailability and from the actual instruction.
        if (only:=ONLY.search(clause)) and not BLOCK.search(clause):
            conditions.append([a,b])
            targets=[m["group"] for m in units if m.end()<=only.start()]
            if (not targets and text[a-1:a]==";" and
                    re.search(r"\b(?:quest[io]|tal[ei])\s+(?:impiant[io]|ascensor[ei])\b",clause,re.I)):
                targets=previous_units
            if len(targets)==1:
                pending=re.findall("[0-9]+",targets[0])
                if explicit_staff:
                    restricted.extend(pending)
        previous_units=[m["group"] for m in units]
        if path and heading and not CHOICE.search(clause) and len(path)==len(units):
            routes.append(dict(direction=heading[1].strip(),ids=path,span=[a,b]))
    if links or conditions:
        conditions.extend(span for span in staff if span not in conditions)
    return links,down,routes,sorted(set(restricted)),sorted(conditions)


def predict(text,weights,*,additional_filter=None):
    result=previous.predict(text,weights,additional_filter=additional_filter)
    result.update(paths=[],assisted=[],condition_spans=[],instruction_mentions=[])
    if "ascensor" not in text.casefold():
        return result
    links,down,paths,assisted,conditions=read(text)
    result.update(paths=paths,assisted=assisted,condition_spans=conditions,instruction_mentions=links)
    result["affected"].extend(down)
    for m in links:
        key=m["id"]
        if key not in result["model"]:
            result["model"].append(key)
            result["evidence"][key]=m["span"]
    result["model"].sort()
    conflicts={c["id"]:c for c in result["conflicts"]}
    for m in down:
        key=m["id"]
        if key in result["model"]:
            row=conflicts.setdefault(key,dict(id=key,affected_spans=[],recommendation_span=result["evidence"][key]))
            row["affected_spans"].append(m["span"])
    result["conflicts"]=list(conflicts.values())
    return result


def compare(source,draft):
    out=previous.compare(source,draft)
    if source.get("paths") or source.get("condition_spans"):
        out["hold"]=True
        out["conditions"]=True
    return out
