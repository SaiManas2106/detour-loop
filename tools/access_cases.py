"""Invented cases with distinct equipment and platform labels. Never train on IDs."""


def cases():
    patterns = (
        # Text, suggested, affected, specific replacement location, condition, stated availability
        ("Elevators {a} and {b} in East Hall (EH) will be offline for inspection.", "", "ab", "", False, ""),
        ("Lift {a} is out of service. Use elevator {b}.", "b", "a", "", False, ""),
        ("Lift {c} in the main building will be down for maintenance.", "", "c", "", False, ""),
        ("{g} ELEVATOR {a} | Out of Service | All\n{g} ELEVATOR {b} | In Service | All", "", "a", "", False, ""),
        ("Lifts {a} and {b} are unavailable. Use lift {c} until further notice.", "c", "ab", "", False, ""),
        ("Lift {u} is offline. Take lift {v}.", "v", "u", "", False, ""),
        ("If staff are present, use lift {a}.", "a", "", "", True, ""),
        ("Use lift {b} only if a guard is present.", "b", "", "", True, ""),
        ("Visitors with large bags: Please use elevator {x}.", "c", "", "", True, ""),
        ("Passengers needing assistance: Use lift {y}.\nPassengers with luggage: Use lift {x}.", "cd", "", "", True, ""),
        ("For step-free access, take lift {u}.", "u", "", "", True, ""),
        ("Lift {c} is closed. As an alternative, lift {d} will be available to reach the hall.", "", "c", "", False, "d"),
        ("If you need level access, use the lift at platforms {p} to {q} and walk to platform {c}.", "", "", "r", True, ""),
        ("Use the elevator near platform {q}.", "", "", "s", False, ""),
        ("For step-free access, take the elevator at the west entrance.", "", "", "w", True, ""),
        ("Use the other lift on the opposite platform.", "", "", "o", False, ""),
        ("Please use the lift by the north entrance.", "", "", "n", False, ""),
        ("Lifts {c}–{d} are closed.", "", "", "", False, ""),
        ("Lifts {c}-{d} are offline.", "", "", "", False, ""),
        ("Lift {a} | In Service | {b}", "", "", "", False, ""),
        ("Escalators {a} and {b} in East Hall will be offline.", "", "", "", False, ""),
        ("If elevators {a} and {b} are offline, call staff.", "", "", "", False, ""),
        ("Platforms {p} to {q} are closed. Use the stairs.", "", "", "", False, ""),
        ("Lift access at platform {p} is unavailable.", "", "", "", False, ""),
        ("Do not use the lift at platform {q}.", "", "", "", False, ""),
        ("Please do not use elevator {x}.", "", "", "", False, ""),
        ("Elevator {a} is not closed. Ask at platform {q}.", "", "", "", False, ""),
        ("Lift {c} in the west hall may be closed for work.", "", "", "", False, ""),
        ("The lift by exit {c} will be closed. Use the stairs.", "", "", "", False, ""),
        ("If you have questions, call the desk. Use lift {c}.", "c", "", "", False, ""),
    )
    for family, (pattern, use, down, place, condition, available) in enumerate(patterns, 1):
        for i in range(6):
            a, b = 2 + i, 11 + i
            k = dict(a=f"{i+1}-01", b=f"{i+1}-02", c=str(a), d=str(b), g=f"PS{i+1}",
                     u=f"K-0{a}", v=f"T-{b}", x=chr(0x245f+a), y=chr(0x245f+b),
                     p=f"{a}A", q=f"{b}B")
            locations = dict(r="platforms {p} to {q}", s="platform {q}", w="west entrance",
                             o="opposite platform", n="north entrance")
            def ids(symbols):
                return sorted(k[j].replace("-", "") if j in "uv" else k[j] for j in symbols)
            # Vary the scene as well as the unit labels for location-only prose.
            lead = f"Concourse {chr(65+i)}. " if family in (15, 16, 17) else ""
            yield dict(id=f"a{family:02}-{i}", family=family, text=lead + pattern.format(**k),
                       expected=ids(use), affected=ids(down), condition=condition,
                       locations=[locations[place].format(**k)] if place else [], available=ids(available))
