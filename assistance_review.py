"""Surface staff instructions and keep equipment comparison separate from movement review."""
from dataclasses import replace
import re
import unicodedata

import instruction_review
import letter_directions
import lift_lists
import work_windows
import work_phases
import japanese_access
import rotating_service
import lift_locations
import lift_relations
import lift_document
import lift_reflow
import closure_evidence
import qualified_lifts
import access_instructions
import multilingual_review
import linked_access
import support_actions
import advice_context
import nordic_access
import passenger_priority
import japanese_works
import work_rows
import boarding_requests
import partial_service
import access_limits
import access_barriers
import shutdown_lists
import numbered_ranges
import indirect_access
import lift_context
import norwegian_actions
import access_evidence
import passenger_scope
import passenger_context
import instruction_groups
import notice_layout
import lift_roles
import clause_reader
import handoff_reader
import audience_role
import approach_reader
import paragraph_reader
import instruction_scope
import prose_review as base
from status_board import outage_ids

load=base.load
parse_ids=base.parse_ids
compare_exits=base.compare_exits
compare_directions=base.compare_directions


def compare(source, draft):
    result = base.compare(source, draft)
    if source.get("purpose_limits"):
        copied = sorted({m["id"] for m in source.get("staff", [])} & set(draft))
        if copied:
            result.update(staff=copied, hold=True)
            if result["status"] in ("manual", "same"):
                result["status"] = "check"
        if any(not entry["ids"] for entry in source["purpose_limits"]):
            result.update(hold=True, conditions=True)
    if source.get("lift_ranges"):
        result.update(hold=True, conditions=True, inside_range=numbered_ranges.overlaps(source, draft))
        if result["status"] == "same":
            result["status"] = "manual"
    if source.get("status_limits") or source.get("availability") or source.get("access_points"):
        result.update(hold=True, conditions=True)
    if source.get("review_only"):
        result["hold"] = True
        if result["status"] == "same":
            result["status"] = "manual"
    return result

# The existing model reads (A15 or 02). Present a numeric-first pair in that
# order only for a clear passenger instruction. Do not generate any new code.
PAIR=re.compile(r"\b(?:lift|elevator)s?[ \t]*\([ \t]*(\d{1,5})([ \t]+or[ \t]+)"
                r"([A-Z]{1,4}\d{1,5})(?=[ \t]*(?:\)|(?:ï¿½[ \t]*)?exit[ \t]+\w+\)))",re.I)
USE=re.compile(r"\b(?:take|use|ride|(?:travel|proceed|walk)\b[^.!?;\n]{0,80}\bto)\s+"
               r"(?:the\s+)?(?:(?:parking|garage|passenger)\s+){0,2}$",re.I)
VETO=re.compile(r"\b(?:not|no|never|avoid|don['’]t|cannot|mustn['’]t|unless|if|until|after|when|"
                r"closed|unavailable|out of service|freight|goods|only|deliveries|staff|instead of|"
                r"minutes|floors|people|passengers|kilograms|kg|respectively|former|latter)\b",re.I)
STAIR=re.compile(r"階段昇降機|チェアメイト")
STAFF=re.compile(r"駅?係員|誘導員|駅員|操作員")
LIMIT=re.compile(r"重量|利用制限|耐荷重|幅[：: ]?[０-９0-9]")


def prepared(text):
    """The length stays constant. Record the two original offsets for every swap."""
    spans={}
    def adapt(m):
        start=max(text.rfind(c,0,m.start()) for c in "\n.!?;")+1
        tail=re.split(r"[.!?;\n]",text[m.end():m.end()+200],maxsplit=1)[0]
        after=tail.partition(")")[2].strip()
        if (not USE.search(text[start:m.start()]) or VETO.search(text[start:m.start()]+" "+tail)
                or (after and not re.match(r"(?:up|down|to|at|near|toward|by)\b",after,re.I))):
            return m[0]
        a,b=m.start(1),m.end(3)
        spans[a,a+len(m[3])]=m.span(3)
        spans[b-len(m[1]),b]=m.span(1)
        return text[m.start():a]+m[3]+m[2]+m[1]
    return PAIR.sub(adapt,text),spans


def contextualize(text):
    normal = lift_lists.normalized(text)
    value,spans=prepared(normal)
    shared = {code: members for kind, members in lift_lists.enumerations(normal)
              if kind == "instruction" for code in members}
    shared.update({code: members for _, members, _ in lift_lists.noun_last(normal) for code in members})
    for m in base.contextualize(value):
        if not spans and not shared:
            yield m
            continue
        original=((key,*spans.get((a,b),(a,b))) for key,a,b in m.codes)
        codes={item for code in original for item in shared.get(code, [code])}
        yield replace(m,codes=tuple(sorted(codes,key=lambda x:x[1])))
    yield from letter_directions.mentions(normal)


def restore(data,spans):
    """Project evidence including conflicts back to exact spans in the original prose."""
    def original(span):
        return list(spans.get(tuple(span),span))
    data["evidence"]={k:original(v) for k,v in data["evidence"].items()}
    for name in ("warnings","affected","excluded","goods","maintenance","instruction_mentions",
                 "map_leads","track_leads"):
        for record in data[name]:
            if "span" in record:
                record["span"]=original(record["span"])
    for record in data["conflicts"]:
        record["recommendation_span"]=original(record["recommendation_span"])
        record["affected_spans"]=[original(s) for s in record["affected_spans"]]


def support(text):
    """Show the source, without making a claim that the device is available."""
    lifts=list(STAIR.finditer(text))
    result={}
    if not lifts:
        return result
    for line in re.finditer(r"[^。\n！？]+[。！？]?",text):
        if not any(line.start()-240<=m.start()<=line.end()+240 for m in lifts):
            continue
        for key,pattern in (("stairlift",STAIR),("staff",STAFF),("limit",LIMIT)):
            if pattern.search(line[0]):
                result.setdefault(key,[]).append(list(line.span()))
    return result


def predict_first(text,weights):
    if not isinstance(text,str) or not text.strip() or len(text)>16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    value,spans=prepared(text)
    result=base.predict(value,weights)
    if spans:
        restore(result,spans)
    result["support"]=support(text)
    evidence={tuple(s) for group in result["support"].values() for s in group}
    if evidence:
        evidence.update(tuple(s) for s in result["condition_spans"])
        result["condition_spans"]=[list(s) for s in sorted(evidence)]
    return result


def normalized(s):
    return "".join(unicodedata.normalize("NFKC",s).casefold().split())


def predict_before_board(text,weights):
    """Keep staff, load, size and timing excerpts separate. Do not interpret eligibility."""
    data=predict_first(text,weights)
    rows=data["support"]
    if not rows:
        return data
    points=rows["stairlift"]
    evidence={tuple(s) for s in data["condition_spans"]}
    for line in re.finditer(r"[^。\n！？]+[。！？]?",text):
        if not any(start<=line.end()+240 and end>=line.start()-240 for start,end in points):
            continue
        fragment=normalized(line[0])
        span=list(line.span())
        tags=[]
        if re.search(r"警備員|案内員|介助員|担当者",fragment):
            tags.append("staff")
        if re.search(r"積載量|耐荷重|荷重|重量|重さ",fragment) and re.search(r"\d(?:kg|キロ)",fragment):
            tags.append("capacity")
        if re.search(r"幅|長さ|奥行|寸法|サイズ",fragment) and re.search(r"\d(?:[cm]m|センチ|ミリ)",fragment):
            tags.append("dimensions")
        if (re.search(r"\d+(?:分|時間|秒)",fragment) and re.search(r"機器|準備|昇降|所要|介助",fragment)
                and re.search(r"要し|要す|かか|所要|程度|ほど|約",fragment)):
            tags.append("duration")
        for key in tags:
            if span not in rows.setdefault(key,[]):
                rows[key].append(span)
            evidence.add(tuple(span))
        if "limit" in rows and span in rows["limit"] and ("dimensions" in tags or "capacity" in tags):
            rows["limit"].remove(span)
            if not rows["limit"]:
                del rows["limit"]
    data["condition_spans"]=[list(s) for s in sorted(evidence)]
    return data


def predict_before_lists(text,weights):
    data=predict_before_board(text,weights)
    for code,span in outage_ids(text):
        base.record_affected(data,code,span)
    return data


def predict_list_first(text, weights):
    value = lift_lists.normalized(text)
    data = predict_before_lists(value, weights)
    lift_lists.extend(data, value, base.record_affected)
    return data


def predict_before_letters(text, weights):
    data = predict_list_first(text, weights)
    lift_lists.project(lift_lists.normalized(text), data,
                       lambda view: predict_before_lists(view, weights), base.record_affected)
    return data


def predict_before_windows(text, weights):
    data = predict_before_letters(text, weights)
    letter_directions.apply(text, data, base.record_affected)
    return data


def predict_before_qualifiers(text, weights):
    data = predict_before_windows(text, weights)
    work_windows.apply(text, data, base.record_affected)
    return data


def predict_before_access(text, weights):
    result = predict_before_qualifiers(text, weights)
    qualified_lifts.apply(text, result, base.record_affected)
    return result


def predict_before_purpose(text, weights):
    result = predict_before_access(text, weights)
    access_evidence.apply(text, result, base.record_affected)
    return result


def predict_scoped(text, weights, *, contextual=False):
    result = predict_before_purpose(text, weights)
    if any(key.translate(qualified_lifts.WIDE) != key for key in result["model"]):
        # Rerun with one-for-one digit folding so a single occurrence cannot
        # survive a purpose exclusion under a second, full-width key.
        result = predict_before_purpose(text.translate(qualified_lifts.WIDE), weights)
    if contextual:
        passenger_context.apply(text, result, base.record_affected)
    else:
        passenger_scope.apply(text, result, base.record_affected)
    return result


def predict_context(text, weights):
    return predict_scoped(text, weights, contextual=True)


def predict_groups(text, weights):
    result = predict_context(text, weights)
    instruction_groups.apply(text, result, base.record_affected)
    return result


def predict_layout(text, weights):
    result = predict_groups(text, weights)
    notice_layout.apply(text, result, base.record_affected)
    return result


def predict_roles(text, weights):
    result = predict_layout(text, weights)
    lift_roles.apply(text, result, base.record_affected)
    return result


def predict_clauses(text, weights):
    result = predict_roles(text, weights)
    clause_reader.apply(text, result, base.record_affected)
    return result


def predict_handoff(text, weights, *, choose=audience_role.select):
    result = predict_roles(text, weights)
    clause_reader.apply(text, result, base.record_affected, choose=choose)
    handoff_reader.apply(text, result, base.record_affected, choose=choose)
    return result


def predict_arrival(text, weights, *, choose=audience_role.select):
    result = predict_handoff(text, weights, choose=choose)
    approach_reader.apply(text, result, base.record_affected)
    return result


def predict_paragraph(text, weights, *, choose=audience_role.select):
    result = predict_arrival(text, weights, choose=choose)
    paragraph_reader.apply(text, result, base.record_affected)
    return result


def predict_instructions(text, weights, *, choose=audience_role.select):
    return instruction_scope.apply(text, predict_paragraph(text, weights, choose=choose))


def predict_restrictions(text, weights, *, choose=audience_role.select):
    result = predict_instructions(instruction_scope.reading_context(text), weights, choose=choose)
    return instruction_scope.verify_context(text, result)


def predict_access_notes(text, weights, *, choose=audience_role.select):
    return access_instructions.apply(text, predict_restrictions(text, weights, choose=choose))


def predict_multilingual(text, weights, *, choose=audience_role.select):
    row = predict_access_notes(text, weights, choose=choose)
    return multilingual_review.apply(text, row, base.record_affected)


def predict_linked(text, weights, *, choose=audience_role.select):
    return linked_access.apply(text, predict_multilingual(text, weights, choose=choose))


def predict_actions(text, weights, *, choose=audience_role.select):
    return support_actions.apply(text, predict_linked(text, weights, choose=choose))


def predict_advice(text, weights, *, choose=audience_role.select):
    return advice_context.apply(text, predict_actions(text, weights, choose=choose))


def predict_nordic(text, weights, *, choose=audience_role.select):
    return nordic_access.apply(text, predict_advice(text, weights, choose=choose))


def predict_priority(text, weights, *, choose=audience_role.select):
    return passenger_priority.apply(text, predict_nordic(text, weights, choose=choose))


def predict_routes(text, weights, *, choose=audience_role.select):
    return passenger_priority.routes(text, predict_priority(text, weights, choose=choose))


def predict_works(text, weights, *, choose=audience_role.select):
    row = predict_routes(text, weights, choose=choose)
    norwegian_actions.apply(text, row)
    return japanese_works.apply(text, row, base.record_affected)


def predict_work_rows(text, weights, *, choose=audience_role.select):
    row = predict_works(text, weights, choose=choose)
    boarding_requests.apply(text, row)
    return work_rows.apply(text, row, base.record_affected)


def predict_dated(text, weights, *, choose=audience_role.select):
    row = predict_work_rows(text, weights, choose=choose)
    return work_rows.prohibit(text, row)


def predict_banks(text, weights, *, choose=audience_role.select):
    row = predict_dated(text, weights, choose=choose)
    access_limits.apply(text, row)
    return partial_service.apply(text, row, base.record_affected)


def predict_sections(text, weights, *, choose=audience_role.select):
    row = predict_banks(text, weights, choose=choose)
    access_barriers.apply(text, row)
    return shutdown_lists.apply(text, row, base.record_affected)


def predict_ranges(text, weights, *, choose=audience_role.select):
    row = predict_sections(text, weights, choose=choose)
    indirect_access.apply(text, row)
    return numbered_ranges.apply(text, row, base.record_affected)


def predict_assignments(text, weights, *, choose=audience_role.select):
    row = predict_sections(text, weights, choose=choose)
    indirect_access.apply(text, row, extended=True)
    numbered_ranges.apply(text, row, base.record_affected, extended=True)
    return lift_context.apply(text, row, base.record_affected)


def predict_phases(text, weights, *, choose=audience_role.select):
    row = predict_assignments(text, weights, choose=choose)
    work_phases.apply(text, row, base.record_affected)
    if row.get("work_windows"):
        row["overlapping_lifts"] = work_phases.concurrent(text, row["work_windows"])
    return japanese_access.apply(text, row)


def predict_rotation(text, weights, *, choose=audience_role.select):
    row = predict_phases(text, weights, choose=choose)
    return rotating_service.apply(text, row, base.record_affected)


def predict_locations(text, weights, *, choose=audience_role.select):
    return lift_locations.apply(text, predict_rotation(text, weights, choose=choose))


def predict_wayfinding(text, weights, *, choose=audience_role.select):
    row = predict_locations(text, weights, choose=choose)
    return lift_locations.apply(text, row, lift_locations.NAMED)


def predict_closures(text, weights, *, choose=audience_role.select):
    row = predict_wayfinding(text, weights, choose=choose)
    lift_locations.apply(text, row, (lift_locations.ENTRANCE,))
    return closure_evidence.apply(text, row, base.record_affected)


def predict_relations(text, weights, *, choose=audience_role.select):
    row = predict_closures(text, weights, choose=choose)
    return lift_relations.apply(text, row, base.record_affected)


def predict_document(text, weights, *, choose=audience_role.select):
    row = predict_relations(text, weights, choose=choose)
    return lift_document.apply(text, row, base.record_affected)


def predict(text, weights, *, choose=audience_role.select):
    # Keep one code point per source character so evidence still indexes the input.
    return predict_document(lift_reflow.unwrap(text), weights, choose=choose)


def changed_support(text,draft,source,target):
    """Compare the original wording, retaining units, qualifiers and source offsets."""
    def clauses(t,spans):
        return sorted(normalized(t[a:b]) for a,b in spans)
    return sorted(k for k in source.keys()&target.keys()
                  if clauses(text,source[k])!=clauses(draft,target[k]))


def compare_draft(text,draft,source,target):
    # A separate movement check stays on the screen. A manual movement
    # referral must not suppress a concrete equipment discrepancy.
    manual=any(r["steps"] and r["steps"]["manual"] for r in (source,target))
    if manual:
        source=dict(source,steps=None)
        target=dict(target,steps=None)
    def assignment_view(row):
        # A separate guard must not cause an early manual return before the
        # existing direction and position comparison has examined both texts.
        spans = [q["span"] for q in row.get("qualified", [])]
        if not spans:
            return row
        return dict(row, condition_spans=[s for s in row["condition_spans"] if s not in spans])

    outcome=instruction_review.compare(text,draft,assignment_view(source),assignment_view(target),
                                       contextualize=contextualize)
    if source.get("purpose_limits") or target.get("purpose_limits"):
        for kind in ("staff", "goods"):
            ids = {x["id"] for row in (source, target) for x in row.get(kind, [])}
            flagged = sorted(ids.intersection(target["model"]))
            if flagged:
                outcome[kind] = flagged
                outcome["status"] = "hold"
        if outcome["status"] == "same":
            outcome["status"] = "manual"
    if source.get("qualified") or target.get("qualified"):
        def guarded(row):
            return {k for hit in row.get("qualified", []) for k in hit["ids"]}
        missing = (guarded(source) & set(target["model"])) - guarded(target)
        def instructions(body, row):
            return sorted(instruction_review.words(body[slice(*hit["span"])])
                          for hit in row.get("qualified", []))
        different = instructions(text, source) != instructions(draft, target)
        outcome["qualifier"] = dict(omitted=sorted(missing), different=different)
        a = access_evidence.audiences(text, source)
        b = access_evidence.audiences(draft, target)
        switched = [dict(label=k, source=a[k], draft=b[k]) for k in sorted(a.keys() & b.keys()) if a[k] != b[k]]
        if switched:
            outcome["audiences"] = switched
            if outcome["status"] != "hold":
                outcome["status"] = "changed"
        if outcome["status"] == "same" and different:
            outcome["status"] = "manual"
    if outcome["status"] == "same" and any(
            r.get(k) for r in (source, target) for k in ("status_limits", "availability")):
        outcome["status"] = "manual"
    if source.get("access_points") or target.get("access_points"):
        def places(row, limited=False):
            return sorted(p["key"] for p in row.get("access_points", []) if not limited or p["restriction"])
        left, right = places(source), places(target)
        omitted = sorted((set(places(source, True)) & set(right)) - set(places(target, True)))
        outcome["places"] = dict(source=left, draft=right, omitted=omitted)
        outcome["hold"] = True
        # A newly recognized landmark must not downgrade an exact, matched ID
        # comparison on an unchanged passage. Equal place sets alone cannot
        # establish this, because two assignments may have traded places.
        unchanged = (outcome["status"] == "same" and outcome["source"]
                     and left == right and not omitted
                     and instruction_review.words(text) == instruction_review.words(draft))
        if not unchanged and outcome["status"] not in ("hold", "changed"):
            outcome["status"] = "changed" if left and right and left != right else "manual"
    approaches = approach_reader.compare(source, target)
    if approaches:
        outcome["approaches"] = approaches
        outcome["hold"] = True
        if approaches["status"] in ("missing", "changed") and outcome["status"] != "hold":
            outcome["status"] = "changed"
        elif outcome["status"] == "same" and approaches["status"] == "uncertain":
            outcome["status"] = "manual"
    if source.get("review_only") or target.get("review_only"):
        outcome["hold"] = True
        if outcome["status"] == "same":
            outcome["status"] = "manual"
    if source.get("lift_ranges") or target.get("lift_ranges"):
        inside = numbered_ranges.overlaps(source, target["model"])
        outcome.update(hold=True, inside_range=inside)
        if inside:
            outcome["status"] = "hold"
        elif outcome["status"] == "same":
            outcome["status"] = "manual"
    phase = work_phases.comparison(text, draft, source, target)
    if phase:
        outcome.update(phase_check=phase, hold=True)
        if phase["changed"]:
            outcome["status"] = "hold"
        elif outcome["status"] == "same":
            outcome["status"] = "manual"
    outcome["movement_review"]=manual
    lift_relations.compare_offers(source, outcome)
    return outcome
