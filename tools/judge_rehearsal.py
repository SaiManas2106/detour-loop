"""Build the offline Q&A rehearsal from the public questions. No submission fields or network."""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "docs" / "judge-questions.md"
TEMPLATE = ROOT / "web" / "rehearsal.html"
OUTPUT = ROOT / "artifacts" / "Judge-rehearsal.html"
SITE = "https://saimanas2106.github.io/detour-loop/"
GIT = "https://github.com/SaiManas2106/detour-loop/blob/main/"
SECTIONS = ("The customer", "Competition", "The simplest alternative", "The AI", "The agent", "Pinecone",
            "Failure", "Business value", "Urgency", "The passenger", "Generalization", "Operational fit",
            "Privacy", "Buying decision")


def link(ref):
    if ref in {SITE+"demo/#minute", SITE+"verify/#search", SITE+"verify/#boston", SITE+"verify/#reminders"}:
        return ref
    parts = urlsplit(ref)
    if parts.scheme or parts.netloc or parts.query or not re.fullmatch(r"(?:\.\./)?[\w-]+\.(?:py|md)", parts.path):
        raise ValueError("Check proof URL")
    file = (SOURCE.parent / parts.path).resolve()
    if not file.is_relative_to(ROOT) or not file.is_file():
        raise ValueError("Missing evidence")
    if parts.fragment:
        headings = re.findall(r"^## (.+)$", file.read_text(encoding="utf-8"), flags=re.M)
        if parts.fragment not in {h.lower().rstrip("?").replace(" ", "-") for h in headings}:
            raise ValueError("Check heading on proof link")
    return GIT + file.relative_to(ROOT).as_posix() + ("#"+parts.fragment if parts.fragment else "")


def parse(text):
    blocks = text.partition("\n---\n")[0].strip().split("\n## ")[1:]
    result = []
    for block, topic in zip(blocks, SECTIONS, strict=True):
        heading, question, answer, follow, reply, evidence = block.strip().split("\n\n")
        if heading != topic or not all(re.fullmatch(r"\*\*[^*\n]+\?\*\*", q) for q in (question, follow)):
            raise ValueError("Missing question or follow-up for " + topic)
        proof = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\) · (.+)", evidence)
        if not proof or not (1 <= len(answer.split()) <= 42 and 1 <= len(reply.split()) <= 30):
            raise ValueError("Check proof or answer length for " + topic)
        result.append(dict(topic=topic, question=question[2:-2], answer=answer, follow=follow[2:-2],
                           reply=reply, label=proof[1], url=link(proof[2]), cue=proof[3]))
    return result


def verify(text, f):
    """Check headline figures against the release calculations, including the stronger baseline."""
    cards = {c["topic"]: c for c in parse(text)}
    n, b, t = f["numbers"], f["briefing"], f["clock"]
    v = f["value"]
    checks = {
        "The simplest alternative": (f"{n['reader']} of {n['versions']} versions versus {n['rule']}",
                                     f"{n['rule_all']} of {n['alerts']} alerts", f"reader got {n['reader_all']}"),
        "The agent": (f"{f['observations']} recorded observations", f"{f['searches']} searched",
                      f"{f['hits']} ranks and scores"),
        "Pinecone": (f"{b['pine']} of {b['answerable']}", f"for {b['word']}.", f"{b['no_answer']} questions"),
        "Failure": (f"{f['holds']} holds and {f['rechecks']} rechecks", f"{f['rejects']} stale"),
        "Business value": (f"{t['ids']:,} Boston alerts", f"{t['clock']} deadline checks",
                           f"{t['stale']} obsolete reminders", "haven’t measured staff time"),
        "Urgency": (t["expiry"], t["edit"]),
        "The passenger": (f"{f['watch']['delay']} seconds later",),
        "Generalization": (f"{f['eligible']} eligible passages", f"{f['operators']} unfamiliar operators",
                           f"{f['languages']}-language replay", "undefined"),
        "Operational fit": (f"{v['recent']['alerts']} recent Boston alerts", f"{v['pairs']} links",
                            f"{v['older']} earlier notices"),
    }
    for topic, snippets in checks.items():
        card = cards[topic]
        if not all(s in " ".join(card[k] for k in ("answer", "reply", "cue")) for s in snippets):
            raise ValueError("Check rehearsal claim for " + topic)


def build():
    cards = parse(SOURCE.read_text(encoding="utf-8"))
    data = json.dumps(cards, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    html = TEMPLATE.read_text(encoding="utf-8")
    if html.count("@CARDS@") != 1:
        raise ValueError("Check rehearsal template")
    return html.replace("@CARDS@", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the generated offline file")
    args = parser.parse_args()
    html = build().encode()
    if args.check:
        if OUTPUT.read_bytes() != html:
            raise ValueError("Refresh the rehearsal file")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(html)
    print(OUTPUT.name, len(SECTIONS), "questions and follow-ups. No microphone or saved responses.")


if __name__ == "__main__":
    main()
