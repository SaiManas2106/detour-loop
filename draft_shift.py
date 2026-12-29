"""A short editorial shift. All decisions come from the same reader as Test notices."""
import notice_demo


SPANISH = "El ascensor 18 está fuera de servicio. Para personas con discapacidad, utilice el ascensor 03."
GLOSS = "Lift 18 is out of service. People with disabilities should use lift 03."
HELP = "If you need extra help boarding, ask one of the crew. Take lift 09."
EXCEPTION = "승강기 51호기는 운행이 중단됩니다.\n대체운행 승강기 : 82호기(비상·화물용) 1대"

# The reference outcome is used only for evaluation. The reader receives the two strings.
CASES = (
    ("Spanish · Draft A", "es", SPANISH, GLOSS,
     "El ascensor 18 está fuera de servicio. Utilice el ascensor 03.",
     "Lift 18 is out of service. Use lift 03.", True),
    ("Spanish · Draft B", "es", SPANISH, GLOSS,
     "Para personas con discapacidad, utilice el ascensor 18.",
     "People with disabilities should use lift 18.", True),
    ("Spanish · Corrected", "es", SPANISH, GLOSS, SPANISH, GLOSS, False),
    ("English · Boarding", "en", HELP, "", "Take lift 09.", "", True),
    ("Korean · Restricted car", "ko", EXCEPTION,
     "Lift 51 is suspended. The replacement, lift 82, is designated for emergencies and freight.",
     "82호기 엘리베이터를 타고 가세요.", "Take lift 82.", True),
)


def assess(label, lang, source, meaning, draft, translation, expected):
    report = notice_demo.inspect(source, draft)
    reading = report["prose"]
    ids, draft_ids = reading["source"], reading["draft"]
    mismatch = set(ids) != set(draft_ids)
    extra = report.get("substitute_check", [])
    condition = reading.get("qualifier", {})
    if extra:
        action = "verify"
    elif reading["blocked"]:
        action = "stop"
    elif condition.get("different"):
        action = "restore"
    elif reading["status"] != "same" or mismatch:
        action = "review"
    else:
        action = "match"
    return dict(label=label, lang=lang, source=source, meaning=meaning, draft=draft, translation=translation,
                sourceIds=ids, draftIds=draft_ids, mismatched=mismatch, status=reading["status"],
                blocked=reading["blocked"], restricted=[i for q in extra for i in q["ids"]],
                omitted=condition.get("omitted", []), action=action, needsReview=expected)


def exercise():
    cases = [assess(*args) for args in CASES]

    def count(f):
        return dict(caught=sum(f(r) for r in cases if r["needsReview"]),
                    unnecessary=sum(f(r) for r in cases if not r["needsReview"]))

    return dict(cases=cases, changed=sum(r["needsReview"] for r in cases),
                numbers=count(lambda r: r["mismatched"]), context=count(lambda r: r["action"] != "match"))
