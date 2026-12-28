"""Read-only, no-network explanation of the local classifier. Never issues a decision."""
from functools import lru_cache

import notice_reader

EXAMPLES = (
    ("Conflicting advice", "Affected equipment: Elevator 29\nDetour: Please use elevator 29."),
    ("A warning and an alternative", "Detour: Do not use lift 1 or 2. Take lift 3."),
    ("Revised wording", "Affected equipment: Elevator 29\nDetour: Please use elevator 41."),
    ("French example", "Équipement concerné : Ascenseur 42\nItinéraire : Utilisez l’ascenseur 37."),
    ("Japanese group", "エレベーター（B、C、D）をご利用ください。"),
)


@lru_cache(maxsize=1)
def _load():
    return notice_reader.load()


def inspect(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 1600:
        raise ValueError("Supply one short notice.")
    data = notice_reader.predict(text, _load())
    marks = []
    for item in data["warnings"]:
        marks.append(dict(span=item["span"], role="warning", id=item["id"]))
    for code in data["model"]:
        marks.append(dict(span=data["evidence"][code], role="suggested", id=code))
    for item in data["conflicts"]:
        for span in item["affected_spans"]:
            marks.append(dict(span=span, role="affected", id=item["id"]))
    return dict(marks=sorted(marks, key=lambda x: x["span"]),
                suggested=data["model"], conflicts=[r["id"] for r in data["conflicts"]])


def fixtures():
    return [dict(name=name, text=text, result=inspect(text)) for name, text in EXAMPLES]
