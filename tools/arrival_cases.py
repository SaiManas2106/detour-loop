"""Contrast edits which keep the lift IDs but change the approach or order."""

ROUTES = (
    ("Tram stop and car park", "From the tram stop", "From the car park"),
    ("Foot and bus", "On foot", "By bus"),
    ("Rail and taxi", "By train", "By taxi"),
    ("Pedestrians and drivers", "For pedestrians", "For drivers"),
    ("Street and garage", "From the street", "From the garage"),
    ("Two entrances", "From the north entrance", "From the south entrance"),
)


def cases():
    for family, (name, left, right) in enumerate(ROUTES):
        for rotation, (a, b) in enumerate((("08", "21"), ("17", "06"), ("54", "38"))):
            def line(label, unit):
                return f"{label}: Take lift {unit}."

            first, second = line(left, a), line(right, b)
            source = first + "\n" + second
            edits = (
                ("Swapped lifts", line(left, b) + "\n" + line(right, a), True),
                ("Starting points removed", f"Take lift {a} or lift {b}.", True),
                ("Lines reordered", second + "\n" + first, False),
                ("Original wording", source, False),
            )
            yield dict(family=family, rotation=rotation, name=name, source=source,
                       ids=[a, b], paths=[left, right], edits=edits)
