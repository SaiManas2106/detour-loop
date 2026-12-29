"""Bind an explicit approach to printed lift occurrences, with no route inference."""
import re

import clause_reader as cr
from passenger_scope import access, unasserted
from handoff_reader import KO_NOUN, KO_ACTION, STOP, KOREAN_INFO, header, LOADING_TITLE

# Only a leading description of how the passenger arrives can label this
# line or the next one. Keep named entrances distinct even on the same road.
LEAD = re.compile(
    r"^(?P<label>"
    r"(?:from|via|at)\s+(?:the\s+)?(?:(?:[\w'-]+)\s+){0,3}"
    r"(?:entrance|building|gate|garage|car park|parking lot|street|bus stop|tram stop|station|taxi rank)"
    r"(?:\s+[a-z0-9]{1,3})?|on foot|by (?:bike|bicycle|bus|train|tram|taxi|car|metro|subway|rail)"
    r"|(?:for )?(?:drivers|pedestrians)|(?:arriving|traveling|travelling) (?:on foot|by (?:bus|train|car|taxi))"
    r"|(?:도보|지하철|버스|승용차|자동차|자가용|대중교통)(?:\s*(?:또는|혹은|및|/)\s*(?:지하철|버스|도보|대중교통))?"
    r"(?:\s*(?:이용|방문)(?:\s*시)?)?|徒歩(?:の場合)?|お車(?:の場合)?|電車(?:の場合)?"
    r"|(?:自行開車|自行开车|步行|搭乘捷運|开车|開車)(?:前往)?)"
    r"(?:\s*[:,、]\s*|\s*$)", re.I)
K_LIST = re.compile(KO_NOUN + r"\s*\(?\s*(?P<ids>\d{1,4}\s*호(?:\s*[,·、]\s*\d{1,4}\s*호){1,9})기")
# A machine or office by a lift is not an instruction to ride that lift.
LOBBY = re.compile(KO_NOUN + r"\s*(?:홀|로비)\s*\((?:[\d\s,·、]+)호기\)")
FIXTURE = re.compile(r"(?:정산기|키오스크|발권기|안내데스크|접수처|매표소)")
WORK_LANDMARK = re.compile(r"(?:직원|관계자|임직원)용?\s*(?:화장실|탈의실|휴게실|식당|사무실)\s*(?:방향|옆|맞은편|근처)")
VISIT_LIMIT = re.compile(r"(?:전화|통화|연락|승인|허가|확인|등록)\s*(?:통화\s*)?후.{0,42}" + KO_NOUN
                         + r"|(?:휴점|휴무|개장 전|오픈 전).{0,26}(?:출입|이용|안내)|(?:개장|오픈)\s*전\s*\(?\d{1,2}:\d\d")
CONDITION = re.compile(
    r"\bif you (?:require|need|rely on) (?:a |an )?(?:step[- ]free|accessible|wheelchair|lift|elevator)\b"
    r".{0,100}\b(?:travel|board|change|continue|connect|alight)\b|"
    r"\bsi (?:vous|l['’]ascenseur).{0,116}ascenseur.{0,80}(?:hors service|indisponible|en panne)|"
    r"(?:荷物|台車).{0,27}場合.{0,64}(?:搬入|エレベータ)", re.I)
STATE = re.compile(r"\b(?:lift|elevator)\s*#?\s*(?P<id>" + cr.UNIT + r")"
                   r"(?:\s+in the (?:[\w'-]+ ){1,4}(?:building|wing|hall|station|garage))?\s+"
                   r"(?:is|will be|remains)\s+"
                   r"(?P<state>inoperable|operational and available)\b", re.I)
SKIP_STATE = re.compile(r"\b(?:if|unless|should|might|may|could|whether|not|never|possibly|example|until|when|"
                        r"only|except|assuming|previously|was|no longer|reopen)\b|[?]", re.I)
REPAIR = re.compile(r"エレベーター?\s*([0-9]{1,4})号機[^。]{0,80}(?:改修|点検|更新)[^。]{0,45}。"
                    r"[^。]{0,31}当該エレベーター?が使用(?:出来|でき)なくなります")
WORK_RIDE = re.compile(r"(?:作業員|職員|従業員|スタッフ)(?:は|のみ|用).{0,14}?"
                       r"(" + cr.UNIT + r")号機\s*(?:\([大小]\))?を(?:ご)?利用し[、,]", re.I)
CORNER = re.compile(r"\b(?:take|use|ride) (?:the )?(?:elevator|lift) #?(" + cr.UNIT + r")"
                    r" (?:located )?(?:at|in|on) (?:the )?"
                    r"((?:north|south|east|west|north[- ]?(?:east|west)|south[- ]?(?:east|west))"
                    r" (?:side|end|corner) of the (?:garage|platform|concourse|building|station))\b", re.I)
FRENCH_SIDE = re.compile(r"(?:utiliser|prendre|emprunter) l['’]ascenseur (?:situé )?"
                         r"(de l['’]autre côté (?:du quai|de la gare|de la station|de la rue))\b", re.I)
END_LIMIT = re.compile(r"\buntil (?:the )?(?:repairs?|works?|maintenance|construction) "
                       r"(?:have been |has been |is |are )?(?:completed?|finished|ends?)\b"
                       r"|\b(?:during|throughout) (?:this|that|the above) (?:period|time|closure)\b", re.I)


def line_ids(data, start, end):
    return [k for k in data["model"] if start <= data["evidence"][k][0] < end]


def visitor_details(data, line, restricted):
    s, start = line.text, line.start
    if not re.search(KO_NOUN, s):
        return
    if FIXTURE.search(s) and not re.search(r"탑승|승차|갈아타", s):
        for hit in LOBBY.finditer(s):
            for token in cr.TOKEN.finditer(s, *hit.span()):
                pos = access.absolute(start, token.span())
                key = access.key(token[0])
                if data["evidence"].get(key) == pos and key in data["model"]:
                    unasserted(data, [(key, pos)])
                    data["excluded"].append(dict(id=key, span=pos, reason="landmark"))
        return
    if STOP.search(s) or KOREAN_INFO.search(s) or set(cr.model.features(s)) & {
            "uncertain", "fault", "return", "prohibition"}:
        return
    # A worker-only restroom mentioned as a landmark cannot restrict the
    # passenger lift. Remove only the staff marks governed by that clause.
    if (not restricted and WORK_LANDMARK.search(s) and len(cr.SUFFIX.findall(s)) == 1
            and not {"crew", "freight"}.intersection(cr.model.features(WORK_LANDMARK.sub("", s)))
            and not re.search(r"(?:전용|한정|만\s*(?:이용|탑승))", WORK_LANDMARK.sub("", s))):
        for hit in cr.SUFFIX.finditer(s):
            if not KO_ACTION.match(s[hit.end():]):
                continue
            members = [(access.key(t[0]), access.absolute(start, t.span())) for t in cr.TOKEN.finditer(s, *hit.span("ids"))]
            positions = [pos for _, pos in members]
            data["staff"] = [r for r in data.get("staff", []) if r["span"] not in positions]
            data["excluded"] = [r for r in data["excluded"] if not (r["span"] in positions and r["reason"] == "staff")]
            data["purpose_limits"] = [r for r in data.get("purpose_limits", []) if not (
                r["kind"] == "staff" and start <= r["span"][0] and r["span"][1] <= line.span[1]
                and set(r["ids"]) <= {k for k, _ in members})]
            cr.emit(data, None, members, "ride", line.span, False)
    for hit in K_LIST.finditer(s):
        if KO_ACTION.match(s[hit.end():]) and not cr.RANGE_TAIL.match(s[hit.end():]):
            members = [(t[0], access.absolute(start, t.span())) for t in cr.TOKEN.finditer(s, *hit.span("ids"))]
            # Carry the final occurrence's role through the shorthand, even when
            # the restriction comes from a preceding line.
            _, pos = members[-1]
            for kind in ("staff", "goods"):
                if any(r["span"] == pos for r in data.get(kind, [])):
                    cr.emit(data, None, members, kind, line.span, False)
                    break
            else:
                if (not restricted and not cr.INFO.search(s) and not re.search(r"전용|한정", s)
                        and not {"crew", "freight"}.intersection(cr.model.features(s))):
                    cr.emit(data, None, members, "ride", line.span, False)


def states(line, data, record):
    s = line.text
    for sentence in cr.SENTENCE.finditer(s):
        for hit in STATE.finditer(sentence[0]):
            if SKIP_STATE.search(sentence[0][:hit.end()]) or "?" in sentence[0] or re.search(
                    r"\b(?:if|unless|only|except|provided|depending|subject to)\b", sentence[0][hit.end():], re.I):
                continue
            key, pos = access.key(hit["id"]), access.absolute(line.start + sentence.start(), hit.span("id"))
            if hit["state"].casefold() == "inoperable":
                cr.emit(data, record, [(key, pos)], "closed", line.span, False)
            elif not any(r["span"] == pos for r in data.get("availability", [])):
                data.setdefault("availability", []).append(dict(id=key, span=pos))
    if not STOP.search(s) and not cr.NEGATED_FAULT.search(s) and len(cr.SUFFIX.findall(s)) == 1:
        for hit in REPAIR.finditer(s):
            cr.emit(data, record, [(hit[1], access.absolute(line.start, hit.span(1)))], "closed", line.span, False)
    if "号機" in s:
        for hit in WORK_RIDE.finditer(s):
            if not STOP.search(hit[0]) and not cr.MISLEADING.search(hit[0]):
                cr.emit(data, None, [(access.key(hit[1]), access.absolute(line.start, hit.span(1)))],
                        "staff", access.absolute(line.start, hit.span()), False)


def locations(data, line, ids):
    s = line.text
    if STOP.search(s) or re.search(r"\b(?:if|no|example|ne|pas|jamais|sans|éviter)\b", s, re.I):
        return
    for pattern in (CORNER, FRENCH_SIDE):
        for hit in pattern.finditer(s):
            if pattern is CORNER and access.key(hit[1]) not in ids:
                continue
            point = access.absolute(line.start, hit.span(pattern.groups))
            places = data.setdefault("access_points", [])
            if not any(row["place"][0] < point[1] and row["place"][1] > point[0] for row in places):
                places.append(dict(place=point, span=line.span, restriction=False,
                                   key=hit[pattern.groups].casefold()))


def apply(text, data, record):
    plain = text.translate(cr.WIDE)
    pending = None
    restricted = False
    labels = set()
    pos = 0
    for raw in plain.split("\n"):
        line = cr.Segment(raw.strip(), pos + len(raw) - len(raw.lstrip()))
        pos += len(raw) + 1
        s, span = line.text, line.span
        if not s or "|" in s:
            pending = None
            restricted = False
            continue
        role = header(s)
        if role or LOADING_TITLE.fullmatch(s):
            restricted = role != "public"
        visitor_details(data, line, restricted)
        states(line, data, record)
        ids = line_ids(data, *span)
        locations(data, line, ids)
        if (CONDITION.search(s) or (VISIT_LIMIT.search(s) and (ids or re.search(r"출입로", s)))
                or (ids and END_LIMIT.search(s))):
            access.guard(data, span, sorted(ids))
        lead = LEAD.match(s)
        if lead:
            label = lead["label"]
            key = " ".join(label.casefold().split())
            if key in labels:
                data["ambiguous_approach"] = True
            labels.add(key)
            pending = dict(label=text[line.start:line.start + len(label)], start=line.start, key=key)
            if lead.end() == len(s):
                continue
        if pending and cr.NOUN.search(s):
            if not ids or STOP.search(s) or s.count(":") > 1:
                data["ambiguous_approach"] = True
            else:
                extent = [pending["start"], span[1]]
                data.setdefault("approaches", []).append(dict(
                    label=pending["label"], key=pending["key"], ids=sorted(ids), span=extent))
                access.guard(data, extent, sorted(ids))
        pending = None
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])


def compare(source, draft):
    """Match by normalized heading, not row index. Repeated keys are ambiguous."""
    left, right = source.get("approaches", []), draft.get("approaches", [])
    if not left:
        return None
    keys = [r["key"] for r in left]
    if len(set(keys)) < 2:
        return None
    ambiguous = any(side.get("ambiguous_approach") for side in (source, draft))
    rows = []
    other = {r["key"]: r for r in right}
    for r in left:
        target = other.get(r["key"])
        rows.append(dict(label=r["label"], source=r["ids"], draft=target["ids"] if target else []))
    if ambiguous or set(other) - set(keys):
        state = "uncertain"
    elif set(keys) - set(other):
        state = "missing"
    elif any(r["source"] != r["draft"] for r in rows):
        state = "changed"
    else:
        state = "matched"
    return dict(status=state, rows=rows, same_ids=sorted(source["model"]) == sorted(draft["model"]))
