"""Recheck one unseen Japanese railway schedule without pooling the two PDF diagnostics."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import copy_sources as extra, rouen_review as rouen

shuttle = rouen.previous
nv = rouen.nv
LABELS = rouen.LABELS.with_name("aichi-labels.json")
READINGS = LABELS.with_name("aichi-readings.json")
LOCK = "a81153530f664e2f86feb47d3aad765c7b70b0b0e4f4a4b5a886775c0a404955"
ALIASES = ("Aichi Loop Railway", "Aichi Loop Railway Company", "Aichi Kanjo Tetsudo",
           "Aikan", "愛知環状鉄道", "愛知環状鉄道株式会社")


def locked():
    raw = LABELS.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != LOCK:
        raise ValueError("Check original references against 95c832c")
    return json.loads(raw)


def prior(folder):
    history = shuttle.previous_passages(folder)
    for study, texts in ((shuttle, shuttle.sources(folder)), (rouen, rouen.inputs(folder))):
        for ref, (key, text) in zip(study.locked(), texts, strict=True):
            if key != ref["id"] or nv.field.p.audit.digest(text) != ref["sha256"]:
                raise ValueError("Changed prior capture")
            history.add(text)
    if len(history) != 2898:
        raise ValueError("Check original history")
    _, controls = extra.previous.audit(folder)
    _, toronto = extra.audit(folder)
    labels, sources = extra.supplements(folder, toronto)
    if labels != json.loads(extra.LABELS.read_bytes()):
        raise ValueError("Check later controls")
    history.update(controls.values())
    history.update(text for _, text in sources)
    return history


def pdf_views(path):
    # Optional capture verification only. The black-ink filter was verified for this
    # specific one-page schedule and is never applied to arbitrary notices.
    import pdfplumber
    import pypdf

    with pdfplumber.open(path) as document:
        page, = document.pages
        visible = page.filter(lambda obj: obj.get("non_stroking_color") == (0.0,))
        return {"aichi": visible.extract_text(), "aichi-all": page.extract_text(),
                "aichi-pypdf": pypdf.PdfReader(path).pages[0].extract_text()}


def digests(ref):
    return {ref["id"]: ref["sha256"], **ref["variants"]}


def captures(folder, ref, verify_pdf):
    base = folder / "source63"
    pdf = base / "aichi.pdf"
    if sha256(pdf.read_bytes()).hexdigest() != ref["document"]:
        raise ValueError("The monthly PDF rotated or changed")
    views = {k: (base / (k + ".txt")).read_text(encoding="utf-8") for k in digests(ref)}
    if verify_pdf and pdf_views(pdf) != views:
        raise ValueError("PDF extraction changed")
    if {k: nv.field.p.audit.digest(t) for k, t in views.items()} != digests(ref):
        raise ValueError("Different text extraction")
    return views


def replay(folder, verify_pdf=False):
    cases = locked()
    shuttle.check_history(cases, LABELS, READINGS, ALIASES)
    ref, = cases
    texts = captures(folder, ref, verify_pdf)
    history = prior(folder)
    packet = nv.scope.street.replay(cases, [(ref["id"], texts[ref["id"]])], history)
    # These are other representations of the very same page, never extra cases.
    weights = nv.field.p.reader.load()
    for key, digest in ref["variants"].items():
        text = texts[key]
        readings = {v: nv.field.w.extract(text, reader(text, weights))
                    for v, reader in nv.panel.operators.VERSIONS.items()}
        packet[key] = dict(digest=digest, length=len(text), readings=readings)
    return packet


def saved():
    raw = READINGS.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != "f85fd82fa2e3b249161adba257eb960c3b9b7b65d03e52b5f171cc61087626d4":
        raise ValueError("Check first Aichi outputs")
    return json.loads(raw)


def extend(panel, packet=None):
    if packet is None:
        packet = saved()
    ref, = locked()
    if set(packet) != set(digests(ref)):
        raise ValueError("Missing or repeated PDF checks")
    for key, digest in digests(ref).items():
        nv.scope.check_item(packet[key], digest)
    return shuttle.append_cases(panel, [ref], {ref["id"]: packet[ref["id"]]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--verify-pdf", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if (args.record or args.verify_pdf) and not args.captures:
        parser.error("Supply original captures")
    if args.record and READINGS.exists():
        parser.error("Preserve the first readings")
    if args.captures:
        result = replay(args.captures, args.verify_pdf)
        extend([], result)
        if args.record:
            with READINGS.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, indent=2)
                out.write("\n")
        if result != saved():
            raise ValueError("Changed first readings")
    packet = saved()
    nv.show("Aichi", extend([], packet), primary=True)
    for key, record in packet.items():
        print(key, "characters", record["length"], record["readings"])


if __name__ == "__main__":
    main()
