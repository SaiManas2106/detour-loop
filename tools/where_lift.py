"""Check unnumbered instructions against the frozen reader and a separate draft edit."""
import argparse
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review as reader
from tools import authority_check, field_panel, priority_check as p

# Fictional pairs, never entered in source transfer or used for training.
# Language, setting, sentence, original place, different place, draft without the place.
CASES = (
    ("en", "Ticket hall", "Use the lift across from the ticket machines.", "across from the ticket machines",
     "next to the ticket machines", "Use the lift."),
    ("en", "Concourse", "Take the elevator beside the library.", "library", "stairs", "Take the elevator."),
    ("en", "Entrance", "Use the lift at the west entrance.", "west entrance", "east entrance", "Use the lift."),
    ("zh", "Station hall", "請改用北側的電梯。", "北側", "南側", "請改用電梯。"),
    ("zh", "Exit sign", "請使用２號出口旁的電梯。", "２號出口旁", "３號出口旁", "請使用電梯。"),
    ("zh", "Ticket barriers", "请改乘车站另一侧的直梯。", "车站另一侧", "车站东侧", "请改乘直梯。"),
    ("ja", "Ticket gate", "改札口の反対側のエレベーターをご利用ください。", "改札口の反対側", "改札口の右側",
     "エレベーターをご利用ください。"),
    ("ja", "Street exit", "７番出口付近のエレベーターをご利用ください。", "７番出口付近", "８番出口付近",
     "エレベーターをご利用ください。"),
    ("sv", "Entrance", "Använd hissen vid norra ingången.", "norra ingången", "södra ingången", "Använd hissen."),
    ("no", "Crossing", "Benytt heisen på motsatt side.", "motsatt side", "vestre side", "Benytt heisen."),
    ("da", "Platforms", "Brug elevatoren ved spor 7.", "spor 7", "spor 9", "Brug elevatoren."),
    ("de", "Main hall", "Bitte nutzen Sie den Aufzug am Nordausgang.", "Nordausgang", "Südausgang",
     "Bitte nutzen Sie den Aufzug."),
    ("fr", "Street side", "Utilisez l’ascenseur côté rue.", "rue", "gare", "Utilisez l’ascenseur."),
    ("es", "Main entrance", "Utilice el ascensor junto a la entrada norte.", "la entrada norte",
     "la entrada sur", "Utilice el ascensor."),
)
LANGUAGES = dict(en="English", zh="Chinese", ja="Japanese", sv="Swedish", no="Norwegian",
                 da="Danish", de="German", fr="French", es="Spanish")
VERSIONS = {"before": reader.predict_rotation, "now": reader.predict_wayfinding}


def locations(text, row):
    return [text[slice(*r["place"])] for r in row.get("access_points", [])]


def scan(text, predict, weights):
    output = predict(text, weights)
    if output["model"] or output["affected"]:
        raise ValueError("Check equipment on a fictional location case")
    return output


def example(case, predict, weights):
    lang, setting, text, original, different, omitted = case
    source = scan(text, predict, weights)
    result = dict(lang=lang, setting=setting, text=text, locations=locations(text, source), drafts={})
    changed = text.replace(original, different)
    if changed == text or omitted == text:
        raise ValueError("Invalid draft exercise")
    for action, phrase in (("move", changed), ("omit", omitted), ("keep", text)):
        dest = scan(phrase, predict, weights)
        check = reader.compare_draft(text, phrase, source, dest)
        points = check.get("places", {})
        before, after = points.get("source", []), points.get("draft", [])
        kind = ("missing" if before and not after else "different" if before and before != after
                else "same" if before else "unclear")
        result["drafts"][action] = dict(text=phrase, places=locations(phrase, dest), kind=kind,
                                         hold=check["hold"], status=check["status"])
    return result


def summarize(rows):
    n = Counter({k: 0 for k in ("changed", "omitted", "same", "false_change")})
    for case, row in zip(CASES, rows, strict=True):
        if row["text"] != case[2]:
            raise ValueError("Check example order")
        m, o, k = (row["drafts"][mode] for mode in ("move", "omit", "keep"))
        got_place = row["locations"] == [case[3]]
        n["changed"] += int(got_place and m["kind"] == "different" and m["hold"]
                            and m["places"] == [case[4]])
        n["omitted"] += int(got_place and o["kind"] == "missing" and o["hold"])
        n["same"] += int(got_place and k["kind"] == "same" and k["hold"])
        n["false_change"] += int(k["kind"] in ("missing", "different") or k["status"] == "changed")
    return dict(n, cases=len(rows))


def exercises():
    weights = reader.load()
    return {name: [example(c, predict, weights) for c in CASES] for name, predict in VERSIONS.items()}


def demo():
    versions = exercises()
    return dict(summary={k: summarize(rows) for k, rows in versions.items()},
                examples=versions["now"], languages=LANGUAGES)


def earlier_texts(folder):
    _, earlier = p.advice_check.previous(folder)
    texts = set(earlier)
    for batch, filename in field_panel.ROUNDS.items():
        rows = p.audit.read("assistance-" + batch)
        texts.update(t for _, t in p.check.captured(folder, filename, rows))
    texts.update(t for _, t in p.check.captured(folder, p.DETOURS, p.audit.read("assistance-detours")))
    controls = dict(p.check.captured(folder, authority_check.FILENAME, authority_check.locked()))
    texts.update(controls.values())
    return texts, controls


def archive(folder):
    """Check all output fields, allowing only added description and location evidence."""
    texts, controls = earlier_texts(folder)
    weights, counts = reader.load(), Counter()
    for t in sorted(texts):
        a, b = [v(t, weights) for v in VERSIONS.values()]
        for field in ("description_spans", "access_points"):
            old, new = a.pop(field, []), b.pop(field, [])
            if any(row not in new for row in old):
                raise ValueError("Lost a prior location or highlight")
            counts[field] += len(new) - len(old)
            if field == "access_points" and len(new) > len(old):
                print("New place", p.audit.digest(t)[:12], len(new)-len(old))
        if a != b:
            raise ValueError("Unexpected change outside location evidence")
        counts["passages"] += 1
    print("Archive", dict(counts))
    for k, t in controls.items():
        print(k, [len(v(t, weights)["description_spans"]) for v in VERSIONS.values()])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    args = cli.parse_args()
    pairs = exercises()
    for key, rows in pairs.items():
        print(key, summarize(rows))
    if args.captures:
        archive(args.captures)
