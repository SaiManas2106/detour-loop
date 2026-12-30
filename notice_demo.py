"""Read-only, no-network explanation of the local classifier. Never issues a decision."""
from functools import lru_cache

import copy_reader
import assistance_review as reader
import lift_steps
import entry_review
from norwegian_actions import cue as passenger_cue

EXAMPLES = (
    ("Conflicting advice", "Affected equipment: Elevator 29\nDetour: Please use elevator 29."),
    ("A warning and an alternative", "Detour: Do not use lift 1 or 2. Take lift 3."),
    ("Revised wording", "Affected equipment: Elevator 29\nDetour: Please use elevator 41."),
    ("French example", "Équipement concerné : Ascenseur 42\nItinéraire : Utilisez l’ascenseur 37."),
    ("Japanese group", "エレベーター（B、C、D）をご利用ください。"),
    ("A lift without an ID", "Lift 42 is closed. Use the other lift near platform 1."),
    ("Limited opening hours", "Main lift unavailable. Only between 9.30 and 17.00, use the lift inside the market."),
    ("Map labels for one exit", "南口エレベーターは使用停止。東口のエレベーターをご利用ください。\n東口エレベーター③\n東口エレベーター⑤\n西口エレベーター⑦"),
    ("Check two exit numbers", "Use the lifts near exits 2 and 9."),
    ("A switched lift number", "Lift 06 is closed. Use lift 02 to reach platform 4."),
    ("A track to verify", "Lift 52 to platform 4. Arrive at platform 4 and use the lift."),
    ("Two lifts, one landmark", "エレベーター（81号機）の隣のエレベーター（23号機）をご利用ください。"),
    ("Maintenance across lines", "エレベーター（３号機）の\n点検作業を行います。反対側のエレベーター（７号機）をご利用ください。"),
    ("Direction without a lift ID", "2. Prendre l’ascenseur direction Jardin."),
    ("Two directions, staff required", "L’ascensore n. 12 è fuori servizio.\nDirezione Porto: utilizzare l’ascensore 8 e poi prendere l’ascensore 15.\nDirezione Parco: utilizzare l’ascensore 8 e poi prendere l’ascensore 16.\nGli ascensori 15 e 16 sono utilizzabili solo con assistenza. Per usarli, contattare il personale."),
    ("Goods and passengers", "Lift 20 is unavailable. Use lift 31 for deliveries only. Passengers should use lift 45."),
    ("Three lifts, no lift numbers", "Take the lift down to the arcade.\nFollow signs for platforms 6/7 and take the lift up to the bridge.\nTake the lift down to the river exit."),
    ("Same numbers, wrong lift", "Lift 12 is unavailable. Use lift 37 to reach the concourse."),
    ("Right lifts, wrong directions", "Lift 56 is unavailable.\nTo exit, take lift 23 to the bridge. Then take lift 41 to the street.\nTo board, take lift 41 to the bridge. Then take lift 23 to the platform."),
    ("A stairlift with staff assistance", "エレベーターの点検中は階段昇降機をご利用ください。操作は駅係員が行います。準備に約８分かかります。積載量は145kg以下です。"),
    ("Two lifts closed together", "Elevators 14 & 18 are out of service. Use the other lift near platform 4."),
    ("Alternating closure dates",
     "南側（07號）電梯將於2027年3月2日至3月4日停用，請改搭北側（19號）電梯。\n"
     "北側（19號）電梯將於2027年3月5日至3月8日停用，請改搭南側（07號）電梯。"),
    ("Same lift, missing condition",
     "Elevator 08 is offline. Use elevator 27 only if a station attendant is present."),
    ("Where is the alternative lift?",
     "Lifts 7-01 and 7-02 in North Hall are offline. "
     "If you need step-free access, use the lift at platforms 4A to 4B and walk to platform 6."),
    ("Same lifts, different passengers",
     "Passengers with luggage: Use lift ①.\nPassengers needing assistance: Use lift ⑫."),
    ("Passenger, staff or freight?",
     "Lift 17 is closed. Staff must use lift 21. Use lift 31 to transport supplies. "
     "Passengers should use lift 04 with a staff escort."),
    ("Shared lift numbers in Chinese", "館內８號電梯暫停使用。請改搭７、９號電梯。"),
    ("Which lifts are for freight?",
     "Freight elevators\nLift 08 | Lift 12\nPassenger lifts\nUse lift 04 with a valid access card."),
    ("Which lobby?",
     "If you need step-free access, use the lift in the lobby by platform 4."),
)


@lru_cache(maxsize=1)
def _load():
    return copy_reader.load()


def inspect(text, draft=None, lift_ids=None):
    if not isinstance(text, str) or not text.strip() or len(text) > 1600:
        raise ValueError("Supply one short notice.")
    data = reader.predict(text, _load())
    review_only = dict(notice=data.get("review_only", []), draft=[])
    points = data.get("access_points", [])
    # A broad description can cover an entire sentence. It must not hide
    # a more specific entity when the renderer consumes spans in order.
    exact = [p["place"] for p in points]
    equipment = [data["evidence"][key] for key in data["model"]]
    equipment.extend(r[field] for r in review_only["notice"] for field in ("span", "proposal"))
    equipment.extend(item["span"] for role in ("staff", "goods") for item in data.get(role, []))
    broad = [[i, j] for i, j in data["description_spans"]
             if not any(i < b and j > a for a, b in exact + equipment)]
    marks = [dict(span=span, role="location", id=None) for span in broad + exact]
    marks.extend(dict(span=x["span"], role="map", id=x["id"]) for x in data["map_leads"])
    check = None
    copied = None
    directions = None
    movements = None
    prose = None
    entries = dict(notice=entry_review.unresolved(text, data), draft=[])
    missing_support = []
    changed_support = []
    if lift_ids is not None:
        copied=reader.compare(data,copy_reader.parse_ids(lift_ids))
    marks.extend(dict(span=x["span"], role="track", id=x["id"]) for x in data["track_leads"])
    if draft is not None:
        if not isinstance(draft,str) or not draft.strip() or len(draft)>1600:
            raise ValueError("Supply one short draft.")
        draft_data=reader.predict(draft, _load())
        review_only["draft"] = draft_data.get("review_only", [])
        if text != draft:
            entries["draft"] = entry_review.unresolved(draft, draft_data)
        missing_support=sorted(data["support"].keys()-draft_data["support"].keys())
        changed_support=reader.changed_support(text,draft,data["support"],draft_data["support"])
        directions=reader.compare_directions(data,draft_data)
        movements=lift_steps.compare(data["steps"],draft_data["steps"])
        places = data["places"] or draft_data["places"]
        explicit=any(row[k] for row in (data,draft_data)
                     for k in ("model", "affected", "maintenance", "goods", "warnings", "availability", "lift_ranges",
                               "status_limits", "access_points", "purpose_limits")
                     if k in row)
        if directions is None and (explicit or (not places and not data["steps"] and not data["support"])):
            prose=reader.compare_draft(text,draft,data,draft_data)
            if "places" in prose:
                # Show what the editor can see, including original case and leading zeros.
                for field, body, rows in (("source", text, points), ("draft", draft, draft_data.get("access_points", []))):
                    prose["places"][field + "_print"] = [
                        body[slice(*r["place"])] for r in sorted(rows, key=lambda p: p["key"])]
        if places:
            check=copy_reader.compare_exits(data,draft_data)
    marks.extend(dict(span=x["span"], role="goods", id=x["id"]) for x in data["goods"])
    marks.extend(dict(span=x["span"], role="staff", id=x["id"]) for x in data.get("staff", []))
    for item in data["warnings"]:
        marks.append(dict(span=item["span"], role="warning", id=item["id"]))
    for code in data["model"]:
        marks.append(dict(span=data["evidence"][code], role="suggested", id=code))
    shown={tuple(m["span"]) for m in marks}
    for ref in data["instruction_mentions"]:
        if tuple(ref["span"]) not in shown:
            marks.append(dict(span=ref["span"], role="suggested", id=ref["id"]))
    for item in data["conflicts"]:
        for span in item["affected_spans"]:
            marks.append(dict(span=span, role="affected", id=item["id"]))
    marks.extend(dict(span=x["span"], role="affected", id=x["id"]) for x in data["maintenance"])
    for item in data["affected"]:
        if (item["span"] not in data.get("closure_links", []) and not data["paths"] and not prose
                and not ("号機" in text and "エレベータ" in text)
                and (not copied or item["id"] not in copied["affected"])):
            continue
        mark=dict(span=item["span"], role="affected", id=item["id"])
        if mark not in marks:
            marks.append(mark)
    periods = data.get("work_windows", [])
    for window in periods:
        for field, role in (("closed", "affected"), ("use", "suggested")):
            mark = dict(span=window[field + "_span"], role=role, id=window[field])
            if mark not in marks:
                marks.append(mark)
    if any(review_only.values()):
        protected = {item["id"] for item in review_only["notice"]}
        for mark in marks:
            if mark["role"] == "suggested" and mark["id"] in protected:
                mark["role"] = "check"
        used = {tuple(m["span"]) for m in marks}
        for item in review_only["notice"]:
            for field in ("span", "proposal"):
                span = item[field]
                if tuple(span) not in used:
                    marks.append(dict(span=span, role="check", id=item["id"]))
                    used.add(tuple(span))
        for comparison in (prose, directions, copied if protected else None):
            if comparison is not None:
                comparison["hold"] = True
                if comparison.get("status") == "same":
                    comparison["status"] = "manual"
    return dict(marks=sorted(marks, key=lambda x: x["span"]), work_windows=periods,
                overlapping_lifts=data.get("overlapping_lifts", []),
                partial_service=data.get("partial_service", []), lift_ranges=data.get("lift_ranges", []),
                range_conflicts=data.get("range_conflicts", []),
                review_only=review_only, substitute_check=data.get("substitute_check", []),
                advice=data.get("advice", []),
                passenger_cue=passenger_cue(text, data),
                qualified=data.get("qualified", []), status_limits=data.get("status_limits", []),
                availability=entry_review.availability(text, data), access_points=points,
                approaches=data.get("approaches", []), entry_review=entries,
                movements=movements, steps=data["steps"], prose=prose,
                support=sorted(data["support"]),missing_support=missing_support,changed_support=changed_support,
                affected=sorted({m["id"] for m in data["affected"]}),
                directions=directions, goods=sorted({m["id"] for m in data["goods"]}),
                staff=sorted({m["id"] for m in data.get("staff", [])}),
                purpose_limits=data.get("purpose_limits", []),
                paths=data["paths"], assisted=data["assisted"], conditions=data["condition_spans"],
                maintenance=sorted({m["id"] for m in data["maintenance"]}),
                spacing_repaired=bool(data["spacing_repaired"]),
                copied=copied, tracks=data["track_leads"],
                update=bool(data["update_spans"]), comparison=check, places=data["places"],
                suggested=data["model"], conflicts=[r["id"] for r in data["conflicts"]])


def arrival_demo(scores):
    """Use the ordinary notice reader for each saved comparison."""
    from tools.arrival_cases import cases
    sample = next(cases())
    drafts = []
    for name, draft, _ in sample["edits"]:
        finding = inspect(sample["source"], draft)["prose"]
        drafts.append(dict(name=name, text=draft, check=finding["approaches"], hold=finding["hold"]))
    paragraph = ("Visitors entering via the west gate should take lift 08. "
                 "If using the east entrance, take lift 21.")
    observed = inspect(paragraph)
    return dict(source=sample["source"], drafts=drafts, scores=scores,
                paragraph=dict(text=paragraph, hints=observed["entry_review"]["notice"]))


def prose_evidence(initial,latest,controls):
    """Keep simulated draft counts beside the exercise, away from live text."""
    before=initial["edits"]["rows"]
    after=latest["edits"]["rows"]
    edits=controls["rows"]
    keys=[row["id"] for row in before]
    if not keys or len(set(keys))!=len(keys) or any(
            keys!=[row["id"] for row in group] for group in (after,edits)):
        raise ValueError("Unpaired draft evidence")
    return dict(n=len(keys),printed=sum(r["swapped"]["printed"] for r in before),
                previous=sum(r["swapped"]["different"] for r in before),
                caught=sum(r["swapped"]["decision"]=="hold" for r in after),
                matching=sum(r["variants"]["both"]==[r["recommended"],[r["affected"]],"same"]
                             for r in edits))


def group_evidence(first, latest):
    """Keep only the aggregate Sound Transit archive experiment in the replay."""
    key = "archive/Sound Transit"
    old, new = (r["summary"][key]["all"] for r in (first, latest))
    for a, b in zip(first["results"], latest["results"], strict=True):
        if (a["id"], a["proposals"]) != (b["id"], b["proposals"]):
            raise ValueError("Check paired draft tests")
    total = old["warnings"] + old["unflagged"]
    if (total != new["warnings"] + new["unflagged"] or old["controls"] != new["controls"]
            or old["n"] != new["n"]):
        raise ValueError("Check paired draft totals")
    return dict(kind="lists", notices=new["n"], conflicts=total, controls=new["controls"],
                previous=[old["warnings"], old["control_warnings"]],
                revised=[new["warnings"], new["control_warnings"]])


def fixtures(proof=None,instructions=None,groups=None):
    examples=[]
    for name,text in EXAMPLES:
        result=inspect(text)
        entry=dict(name=name,text=text,result=result)
        variants=()
        if name=="Same numbers, wrong lift":
            entry["proof"]=proof
            variants=(("Swapped lift roles","Lift 37 is unavailable. Use lift 12 to reach the concourse."),
                      ("Copied the outage","Lift 12 is unavailable. Use lift 12 to reach the concourse."),
                      ("No replacement ID","Lift 12 is unavailable. Ask staff for help."),
                      ("Corrected wording","Lift 12 is unavailable. Take lift 37 to reach the concourse."))
        elif name=="Right lifts, wrong directions":
            header,out,back=text.splitlines()
            if instructions:
                entry["proof"]=dict(kind="instructions",sequence=instructions["numeric"],desk=instructions["desk"])
            variants=(("Boarding and exit labels switched",text.replace("To exit,","To board,",1)
                        .replace("\nTo board, take lift 41","\nTo exit, take lift 41")),
                      ("Exit lifts reversed","\n".join((header,out.replace("23","41").replace("41 to the street","23 to the street"),back))),
                      ("Whole paragraphs moved","\n".join((header,back,out))),
                      ("Unclear rewrite",header+"\nUse lifts 23 and 41 as needed."))
        elif name=="A stairlift with staff assistance":
            variants=(("Staff and limits omitted",text.partition("。")[0]+"。"),
                      ("Load limit omitted",text.rsplit("。",2)[0]+"。"),
                      ("Original wording",text),
                      ("Load limit changed",text.replace("145kg","165kg")))
        elif name=="Two lifts closed together":
            entry["proof"] = groups
            variants = (("Use the second closed lift", "Use lift 18 to reach platform 4."),
                        ("Use the first closed lift", "Use lift 14 to reach platform 4."),
                        ("Keep the location only", "Use the other lift near platform 4."))
        elif name=="Same lift, missing condition":
            variants = (("Condition omitted", text.partition(" only if")[0] + "."),
                        ("Condition changed", text.replace("a station attendant is present", "the side gate is open")),
                        ("Original condition kept", text),
                        ("Closed lift copied", "Use elevator 08."))
        elif name=="Where is the alternative lift?":
            variants = (("Walking destination used as lift location", text.replace("platforms 4A to 4B", "platform 6")),
                        ("Access condition omitted", text.replace("If you need step-free access, u", "U")),
                        ("Closed lift copied", "Use lift 7-02."),
                        ("Location and condition kept", text))
        elif name=="Same lifts, different passengers":
            variants = (("Passenger groups swapped", text.translate(str.maketrans("①⑫", "⑫①"))),
                        ("Passenger groups omitted", "Use lift ①. Use lift ⑫."),
                        ("Same instructions in reverse order", "\n".join(reversed(text.splitlines()))))
        elif name=="Passenger, staff or freight?":
            variants = (("Use the staff lift", "Use lift 21."),
                        ("Use the delivery lift", "Use lift 31."),
                        ("Omit the escort", "Use lift 04."),
                        ("Keep the staff escort", text))
        elif name=="Shared lift numbers in Chinese":
            variants = (("Recommend the closed lift", "Use lift 8."),
                        ("Drop one alternative", "Use lift 7."),
                        ("Keep both alternatives", "Use lift 7 or lift 9."))
        elif name=="Which lifts are for freight?":
            variants = (("Send riders to a freight lift", "Use lift 08."),
                        ("Drop the card requirement", "Use lift 04."),
                        ("Keep the full instruction", text))
        elif name=="Which lobby?":
            variants = (("Change the platform", text.replace("platform 4", "platform 6")),
                        ("Drop the access condition", "Use the lift in the lobby by platform 4."),
                        ("Keep the original wording", text))
        if variants:
            entry["drafts"]=[dict(name=label,text=draft,reading=inspect(text,draft))
                             for label,draft in variants]
        if result["paths"]:
            # The invented example has two destinations and a shared first lift.
            first,second,conditions=text.splitlines()[1:]
            def exchange(a,b):
                return a.partition(":")[0]+":"+b.partition(":")[2]
            variants=(
                ("Swapped destinations",[exchange(first,second),exchange(second,first),conditions]),
                ("Missing assistance note",[first,second]),
                ("Corrected draft",[second,first,conditions]),
            )
            entry["drafts"]=[]
            for label,lines in variants:
                draft="\n".join(lines)
                entry["drafts"].append(dict(name=label,text=draft,comparison=inspect(text,draft)["directions"]))
        if result["steps"] and not result["steps"]["manual"]:
            first,mid,last=text.splitlines()
            variants=(("Missing middle step",first+"\n"+last),
                      ("Reversed last step","\n".join((first,mid,last.replace("down","up")))),
                      ("Different platforms",text.replace("6/7","3/4")),
                      ("Original steps",text))
            entry["drafts"]=[dict(name=label,text=draft,movements=inspect(text,draft)["movements"])
                             for label,draft in variants]
        examples.append(entry)
    return examples


def exit_examples(source):
    """The source keys are from the Sapporo retest. All drafts are invented."""
    drafts = [("Shortened draft","Use the lift near exit 4."),
              ("Changed number","Use the lifts near exits 4 and 1."),
              ("Both locations","Use the lifts near exits 4 and 6.")]
    return [dict(name=name, text=text,
                 result=copy_reader.compare_exits(dict(places=source["places"],
                                                            update_spans=source["updates"]),
                                                       copy_reader.predict(text,_load())))
            for name,text in drafts]


def copy_demo(labels, decisions):
    """Three authored drafts scored against saved reader outputs, without original prose."""
    items = {r["id"]:r for r in decisions["rows"] if r["cohort"]!="prior"}
    index = {r["id"]:r for r in labels}
    examples=[]
    for key,variant in (("copy-03","substituted"),("copy-06","unchanged"),("copy-05","omitted")):
        row=items[key]
        source=index[key]
        numbers=row["drafts"][variant]
        examples.append(dict(station=source["station"], url=source["url"],
                             affected=source["affected"], expected=source["expected"], draft=numbers,
                             result=copy_reader.compare_ids(row["readings"]["current"],numbers),
                             literal=not bool(set(numbers)-set(row["printed"]))))
    groups=decisions["summary"]["by_group"]
    def combined(method,k):
        return sum(groups[group]["decisions"][method].get(k,0) for group in ("initial","later"))
    return dict(examples=examples, total=combined("current","total"), original=combined("first","correct"),
                revised=combined("current","correct"), literal=combined("any_number","correct"),
                changes=combined("current","changed"), missed=combined("any_number","missed"))


def archive_demo(status,scale,paired):
    """Saved readings for two copies. One draft changes the advice, one preserves it."""
    examples = []
    for phase,key,title,description,correct in (
        ("initial","688784","Worcester · Union Station",
         "The notice directed readers to a lift in the main building without giving its number.",False),
        ("early","346133","Quincy Adams",
         "The notice directed readers to the adjacent lift.",True)):
        row = next(item for item in status[phase] if item["id"]==key)
        draft = row["after"] if correct else row["affected"]
        source = dict(model=row["after"],affected=[dict(id=i) for i in row["affected"]],
                      conflicts=row["conflict"],update_spans=row["updated"])
        examples.append(dict(title=title,alert=key,description=description,
                             affected=row["affected"],expected=row["after"],draft=draft,
                             result=reader.compare(source,draft),
                             url="https://performancedata.mbta.com/",literal=True))
    all_rows = scale["all"]
    controls = paired["all"]
    unchanged = controls["after"]["unchanged"]
    return dict(examples=examples,inserted=all_rows["n"],before=all_rows["before"]["manual"],
                flagged=all_rows["after"]["hold"],bodies=all_rows["distinct_bodies"],
                controls=controls["n"],false_flags=unchanged.get("hold",0)+unchanged.get("check",0),
                matched_bodies=paired["first_body"]["n"])
