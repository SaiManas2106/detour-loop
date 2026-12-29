"""Fictional, prelabelled regression checks. ID rotation does not add new authors."""


def cases():
    rows = (
        # template, recommended, affected, condition on the alternative, available
        ("If elevator {a} is out of service, use elevator {b}.", "b", "", True, ""),
        ("When lift {a} is closed, take lift {b}.", "b", "", True, ""),
        ("If you need space and lift {a} is not available you can use lift {b} or {c}.", "bc", "", True, ""),
        ("Use lift {b} only if lift {a} is closed.", "b", "", True, ""),
        ("Only use elevator {b} if elevator {a} is unavailable.", "b", "", True, ""),
        ("Take elevator {b} unless the entrance is locked.", "b", "", True, ""),
        ("If you cannot use stairs, please use lift {c}.", "c", "", True, ""),
        ("Use lift {b} while lift {a} is being serviced.", "b", "", True, ""),
        ("Lift {a} will be off line for inspection. Use lift {b}.", "b", "a", False, ""),
        ("Elevator #{a} is offline until Friday.", "", "a", False, ""),
        ("Lift {a} is not available. Please use lift {b}.", "b", "a", False, ""),
        ("Elevators No. {a} and No. {c} will be out of service.", "", "ac", False, ""),
        ("Lifts Nos. {b} & {c} are temporarily closed.", "", "bc", False, ""),
        ("For replacement of lifts No. {a} and No. {b} at the west entrance, both lifts will be unavailable.", "", "ab", False, ""),
        ("為配合{a}號及{c}號電梯更新工程，該兩部電梯將暫停使用。", "", "ac", False, ""),
        ("因{a}号和{b}号电梯维修，这两台电梯将暂停使用。", "", "ab", False, ""),
        ("Lift {a} will be available for levels 2–5. Lift {c} will be off-line during repairs.", "", "c", False, "a"),
        ("Elevator {b} will be available with service to floors 1-4.", "", "", False, "b"),
        ("Lift {a} may be offline. Please ask at the desk.", "", "", False, ""),
        ("Elevators No. {a} and No. {b} are not closed.", "", "", False, ""),
        ("Lift {a} is out of service only if work is scheduled.", "", "", False, ""),
        ("Could lift {b} be offline?", "", "", False, ""),
        ("If lift {a} is unavailable, do not use elevator {c}.", "", "", False, ""),
        ("Use lift {b}. If you need help, call the desk.", "b", "", False, ""),
        ("If it rains, trains may be late. Take elevator {c}.", "c", "", False, ""),
        ("Lifts {a} and {b} will be closed. Use lift {c}.", "c", "ab", False, ""),
        ("Escalators No. {b} and No. {c} are offline.", "", "", False, ""),
        ("Platforms {a} and {b} are closed. Use the other lift.", "", "", False, ""),
        ("若{a}號及{b}號電梯更新，該兩部電梯將暫停使用。", "", "", False, ""),
        ("{a}號及{b}號電梯施工，該兩部電梯並未暫停使用。", "", "", False, ""),
    )
    for n, (template, use, down, condition, available) in enumerate(rows, 1):
        for i in range(8):
            ids = dict(a=str(41+i), b=str(207+3*i), c=f"{11+i:03}")
            yield dict(id=f"q{n:02}-{i}", text=template.format(**ids), family=n,
                       expected=sorted(ids[k] for k in use), affected=sorted(ids[k] for k in down),
                       available=sorted(ids[k] for k in available), condition=condition)
