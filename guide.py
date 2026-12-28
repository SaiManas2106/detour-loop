"""Read the two equipment fields in a pasted single-station access table."""
import re
from language import RX


def read_station(text, rules=RX):
    """Return local inventory IDs and row evidence. No operating status is inferred."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip(" \n")
    rows = (text.splitlines() if "\t" in text else re.split(r"\n[ \t]*\n+", text)) if text else []
    evidence, unresolved = [], []
    for number, line in enumerate(rows, 1):
        fields = [cell.strip() for cell in line.split("\t" if "\t" in text else "\n")]
        # Missing internal field in a vertically copied table. A named location
        # can never supply an equipment number.
        if (len(fields) == 2 and "guideLocation" in rules and "\t" not in text
                and rules["guideLift"].fullmatch(fields[0]) and rules["guideLocation"].fullmatch(fields[1])):
            fields.insert(1, "-")
        if len(fields) != 3 or not all(fields):
            unresolved.append(number)
            continue
        for column, cell in enumerate(fields[:2], 1):
            match = rules["guideLift"].fullmatch(cell)
            if match:
                for raw in rules["guideSplit"].split(match[1]):
                    code = re.sub(r"^([a-z]+)-", r"\1", raw, flags=re.I).upper()
                    evidence.append(dict(row=number, column=column, code=code, location=fields[2]))
            elif not rules["guideOther"].fullmatch(cell):
                unresolved.append(number)
    return dict(ids=sorted({e["code"] for e in evidence}), evidence=evidence,
                unresolved=sorted(set(unresolved)), rows=len(rows))
