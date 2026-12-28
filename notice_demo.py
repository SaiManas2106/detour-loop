"""Read-only, no-network explanation of the local classifier. Never issues a decision."""
from functools import lru_cache

import location_reader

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
)


@lru_cache(maxsize=1)
def _load():
    return location_reader.load()


def inspect(text, draft=None):
    if not isinstance(text, str) or not text.strip() or len(text) > 1600:
        raise ValueError("Supply one short notice.")
    data = location_reader.predict(text, _load())
    marks = [dict(span=span, role="location", id=None) for span in data["description_spans"]]
    marks.extend(dict(span=x["span"], role="map", id=x["id"]) for x in data["map_leads"])
    check = None
    if draft is not None:
        if not isinstance(draft,str) or not draft.strip() or len(draft)>1600:
            raise ValueError("Supply one short draft.")
        check = location_reader.compare_exits(data,location_reader.predict(draft,_load()))
    for item in data["warnings"]:
        marks.append(dict(span=item["span"], role="warning", id=item["id"]))
    for code in data["model"]:
        marks.append(dict(span=data["evidence"][code], role="suggested", id=code))
    for item in data["conflicts"]:
        for span in item["affected_spans"]:
            marks.append(dict(span=span, role="affected", id=item["id"]))
    return dict(marks=sorted(marks, key=lambda x: x["span"]),
                update=bool(data["update_spans"]), comparison=check, places=data["places"],
                suggested=data["model"], conflicts=[r["id"] for r in data["conflicts"]])


def fixtures():
    return [dict(name=name, text=text, result=inspect(text)) for name, text in EXAMPLES]


def exit_examples(source):
    """The source keys are from the Sapporo retest. All drafts are invented."""
    drafts = [("Shortened draft","Use the lift near exit 4."),
              ("Changed number","Use the lifts near exits 4 and 1."),
              ("Both locations","Use the lifts near exits 4 and 6.")]
    return [dict(name=name, text=text,
                 result=location_reader.compare_exits(dict(places=source["places"],
                                                            update_spans=source["updates"]),
                                                       location_reader.predict(text,_load())))
            for name,text in drafts]
