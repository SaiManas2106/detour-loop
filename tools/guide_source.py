"""Reproduce the structured Delhi Metro wayfinding sample from a local PDF.

The historical accessibility guide is a table, not a set of outage alerts.
Labels come from the guide's access and internal lift columns. They were
checked by AI and have no independent human or operator verification.
Use a locally obtained guide. This module downloads and publishes nothing.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re


URL = "https://delhimetrorail.com/otherdocuments/Divyangjan%20Website-6-03-21.pdf"
PDF_SHA256 = "60aca5e560f3eede66cd573ca7ba264808fdd1386669592a531abf66d940f7ba"
ROWS_SHA256 = "549b2ef4693dc8626a5218ba0cd006fb0b3b965ce58b6854d5883c44bbc67975"

# Two stations appeared in previously inspected material. The historical name
# for Madhuban Chowk is listed at https://egazette.gov.in/WriteReadData/2026/276886.pdf#page=8
EXCLUDED = {"haiderpur badli mor", "madhuban chowk", "pitampura"}


def _normalized(text):
    return " ".join(re.findall(r"[0-9a-z]+", text.casefold()))


def _lift_ids(cell):
    """Read only the leading equipment field. Gate numbers are separate."""
    if not cell or cell.startswith(("Gate", "Only", "Main", "Not Required", "-")):
        return []
    match = re.match(r"^Lift No\.\s*(\d+[A-Z]?(?:[&,]\d+[A-Z]?)*)(?:\s|$)", cell)
    if not match:
        raise ValueError("Unexpected access or internal lift field")
    return re.split(r"[&,]", match[1])


def _stations(pdf):
    """Preserve printed order and expand vertical merges within the table."""
    stations = {}
    serials = set()
    count = 0
    serial = name = None
    for page in pdf.pages:
        tables = page.extract_tables()
        if len(tables) != 1:
            raise ValueError("Expected one table per guide page")
        table = tables[0]
        for index, (number, station, access, inside, location) in enumerate(table):
            if not access or number == "S/N":
                continue
            if number:
                serial = int(number)
                serials.add(serial)
                # Several interchanges have multiple line-specific entries.
                name = re.sub(r"\s*\((?:L-.*|AEL)\)$", "", station)
            if serial is None or not name or index == 0:
                raise ValueError("Unresolved station in guide")
            if inside is None:
                inside = table[index - 1][3]
            if location is None:
                location = table[index - 1][4]
            if not location or inside is None:
                raise ValueError("Unresolved merged cell in guide")

            group = stations.setdefault(name, {
                "page": page.page_number, "serials": [], "passages": [], "labels": set()
            })
            if serial not in group["serials"]:
                group["serials"].append(serial)
            # Original fields 3–5 form the input. The location column may
            # mention landmarks, so only fields 3–4 supply the reference IDs.
            group["passages"].append("\n".join(x for x in (access, inside, location) if x))
            group["labels"].update(_lift_ids(access), _lift_ids(inside))
            count += 1
    if count != 390 or serials != set(range(1, 232)) or len(stations) != 227:
        raise ValueError("Guide table structure differs from the original extraction")
    return stations


def read_guide(pdf_path):
    """Return all 218 station records, verifying both input and extraction."""
    raw = Path(pdf_path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PDF_SHA256:
        raise ValueError("The PDF differs from the frozen Delhi Metro guide")
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError("Optional guide extraction requires pdfplumber==0.11.9") from exc

    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        stations = _stations(pdf)
    rows = []
    seen = set()
    for name, group in stations.items():
        if _normalized(name) in EXCLUDED:
            continue
        text = "\n\n".join(group["passages"])
        key = _normalized(text)
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "id": "dmrc-" + "-".join(f"{n:03d}" for n in group["serials"]),
            "station": name,
            "text": text,
            "expected": sorted(group["labels"]),
            "url": f"{URL}#page={group['page']}",
        })
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    if hashlib.sha256(payload.encode("utf-8")).hexdigest() != ROWS_SHA256:
        raise ValueError("Station records differ from the frozen sample. Check pdfplumber version.")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_path", type=Path, help="Local copy of " + URL.replace("%", "%%"))
    records = read_guide(parser.parse_args().pdf_path)
    positives = sum(bool(r["expected"]) for r in records)
    links = sum(len(r["expected"]) for r in records)
    print(f"Verified {len(records)} stations, {positives} with listed lifts, "
          f"{len(records) - positives} controls, {links} distinct station/lift pairs.")
