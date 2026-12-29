"""Find equipment under maintenance and unnumbered directions, preserving source spans."""
import re
import status_reader as previous

load=previous.load
contextualize=previous.contextualize
parse_ids=previous.parse_ids
compare_exits=previous.compare_exits

# A genitive after the unit can join it to work described on the following
# printed line. Do not follow a second item, blank paragraph or new sentence.
SUBJECT=re.compile(r"エレベータ[ー]?[ \t　（(]*$")
JOIN=r"[ \t　]*(?:\r?\n[ \t　]*)?"
WORK=re.compile(r"^"+JOIN+r"号機[）)]?[ \t　]*の"+JOIN+
                r"(?:[ァ-ヶー一-龯]{1,14})?(?:点検|取替|入替|交換|修繕|修理|補修|更新|改修|保守)"
                r"(?:作業|工事)?(?:を|のため|に伴|につき|予定|中|期間|[、。 \t\r\n]|$)")
ACTION=re.compile(r"ご利用|お使い|お乗り|お進み|ご使用")
CLAUSE=re.compile(r"[^.!?;\n]+")
# French infinitive and repeated-use instructions. A station, direction,
# route number or step number cannot by itself identify a lift.
DIRECT=re.compile(r"(?:^|[,:–—-]\s*|\b(?:veuillez|pouvez|devez|puis|pour)\s+)"
                  r"(?:re)?(?:prendre|prenez|emprunter|empruntez|utiliser|utilisez)\s+"
                  r"(?:l['’]\s*(?:autre\s+)?|un(?:\s+autre)?\s+|les\s+(?:autres\s+)?)"
                  r"ascenseurs?\b",re.I)
VETO=re.compile(r"\b(?:ne|pas|jamais|sans|aucun|aucune|interdit|panne|arrêt|fermé\w*|hors|"
                r"indisponible\w*|impossible|évitez|éviter|défense|condamné\w*|si|sauf|plus)\b"
                r"|\bn['’]",re.I)
NUMBERED=re.compile(r"^\s*(?:n[o°º]\s*|numéro\s+|#\s*)?(?:[A-Z]{0,4}[- ]?\d|[A-Z]\b)")


def maintenance(text,m):
    if m.style!="native" or len(m.codes)!=1:
        return False
    _,a,b=m.codes[0]
    if not SUBJECT.search(text[max(0,a-24):a]):
        return False
    tail=text[b:b+92]
    match=WORK.match(tail)
    if not match or "エレベータ" in match[0]:
        return False
    # A different directive after a comma cannot change this mention's role.
    rest=re.split("[。、；！？\n]",tail[match.end():],maxsplit=1)[0]
    return not ACTION.search(rest)


def additional(text,existing,starts):
    for line in CLAUSE.finditer(text):
        a,b=line.span()
        fragment=line[0].strip()
        if (not fragment or any(u<b and v>a for u,v in existing)
                or any(a<=i<b for i in starts) or VETO.search(fragment)):
            continue
        command=DIRECT.search(fragment)
        if command and not NUMBERED.match(fragment[command.end():]):
            start=a+len(line[0])-len(line[0].lstrip())
            yield [start,start+len(fragment)]


def predict(text,weights,*,additional_filter=None):
    work=[]
    def is_work(source,m):
        if not maintenance(source,m):
            return bool(additional_filter and additional_filter(source,m))
        key,a,b=m.codes[0]
        work.append(dict(id=key,span=[a,b]))
        return True

    result=previous.predict(text,weights,additional_filter=is_work)
    result["maintenance"]=work
    if "ascenseur" in text.casefold():
        starts={a for mention in contextualize(text) for _,a,b in mention.codes}
        spans=result["description_spans"]
        result["description_spans"]=sorted(spans+list(additional(text,spans,starts)))
    return result


def compare(source,draft):
    result=previous.compare(source,draft)
    subjects={x["id"] for x in source.get("maintenance",[])}
    work=sorted(subjects & set(draft))
    result["maintenance"]=work
    if subjects.intersection(source["model"]):
        result["hold"]=True
    if work:
        result["hold"]=True
        if result["status"]=="manual":
            result["status"]="check"
    return result
