"""Authored teaching contrasts. None are counted as evaluation examples."""
from itertools import product


def exercises():
    # Keep the same ID in positive, negative and neutral frames.
    patterns = [
        ("lift 09", ["09"]), ("elevator #63", ["63"]),
        ("lifts 14 and 18", ["14", "18"]), ("elevator C", ["C"]),
        ("elevators RX2 or RX5", ["RX2", "RX5"]), ("K-11 elevator", ["K11"]),
        ("BAG-1, BAG-2 and BAG-3", ["BAG1", "BAG2", "BAG3"]),
    ]
    use = (
        "During the planned work, please use {}.",
        "Use {} instead.", "The other option is to take {} to the destination.",
        "Wheelchair users may take {} in the neighboring hall.",
        "Passengers can travel via {} for access to upper levels.",
        "Visitors should proceed to {}.", "We recommend {} for the main entrance.",
        "For step-free access, follow the signs to {}.",
        "Get to the shuttle through the use of {}.",
        "Alternative route through {}.", "Accessible alternative: {}.",
        "We are directing visitors to the north lobby and {}.",
        "Use the stairs or {} around the corner.", "Detour to {}.",
        "Use {} for all deliveries and passenger access.",
        "For access to the west side go to {}.",
        "Walk along the bridge to {}.", "Route via {}.",
        "This entrance will be accessed by using {} in the meantime.",
        "Please use the adjacent {} during the interruption.",
    )
    other = (
        "No access via {}.", "Do not use {} until further notice.",
        "Teams are planning to repair the {} at the station.",
        "We need to modernize the {} in this building.", "We plan to replace the {} at this location.",
        "The contractor will refurbish the {} over the summer.",
        "A technician is repairing {}.", "Look for a notice next to {}.",
        "The phone is located near {}.", "The maintenance of {} will begin in July.",
        "Walk past {} to the accessible entrance.", "Only use the call button beside {}.",
        "There is no need to use {}.", "We have returned {} to service.",
        "The route will be through {} after the repairs are complete.",
        "Please avoid {}.", "Use the ramp instead of {}.",
        "Service interruption: {}.", "The signs show the location of {}.",
        "Renovation of {} in the old wing.", "Do not wait for {}.",
        "Building maintenance will remove {}.",
    )
    for (noun, ids), (label, patterns_to_apply) in product(patterns, [(True, use), (False, other)]):
        for frame in patterns_to_apply:
            yield dict(text=frame.format(noun), expected=ids if label else [])
    for i, subject in enumerate(["Elevator 72", "Lift A", "Garage elevator #10"]):
        for tail in ("is the designated alternate route", "can be used to reach reception",
                     "is the recommended alternative", "will be the alternative for passengers",
                     "should be used for access during this work", "is available for use instead",
                     "is an alternate accessible option", "will grant access to the upper concourse"):
            yield dict(text=f"{subject} {tail}.", expected=[["72", "A", "10"][i]])
        for tail in ("by the lobby will be taken out of service", "is back in operation",
                     "has been repaired", "is the only equipment affected", "will be shut down",
                     "will have intermittent service", "has been restored", "is out of order",
                     "is temporarily offline", "is currently unavailable", "will undergo maintenance",
                     "will reopen on Friday", "remains operational", "is next to the library",
                     "on Level 7 is not available", "between the lobby and parking is down",
                     "is now working", "near the entrance will stop running",
                     "outage", "is reserved for contractors", "provides access to the lobby",
                     "serves the upper concourse", "is the closest to the main lobby",
                     "is off limits", "is for staff only", "is closed for repairs", "at Gate C"):
            yield dict(text=f"{subject} {tail}.", expected=[])
        yield dict(text=subject, expected=[])
    for noun, ids in patterns[:5]:
        yield dict(text=f"Lift H7 is closed, please use {noun}.", expected=ids)
        yield dict(text=f"Use {noun} while lift H7 is closed.", expected=ids)
        yield dict(text=f"Take {noun} instead of lift H7.", expected=ids)
        yield dict(text=f"Other options include {noun} in the next building.", expected=ids)
        yield dict(text=f"During the repair {noun} will be available as an alternative.", expected=ids)
        yield dict(text=f"Replacement work will be carried out on {noun}.", expected=[])
        yield dict(text=f"Closure of {noun} from 1 to 5.", expected=[])
        for frame in (
            "Areas serviced by the {}.", "Residential units served by the {}.",
            "The hallway by the {}.", "Service is provided by the {}.",
            "The entrances are normally served by the {}.", "Access was provided by the {}.",
            "The hall serviced by {}.", "Some levels are served by {}.",
            "The building has {} in the east wing.", "North | {} | unknown | Other lifts available.",
            "{} | Repairs | Please use another lift.", "{} serving offices will operate as usual.",
            "{} will not stop at this level but may still be accessed at street level.",
            "In the interim, {} is functional and provides access to all floors.",
            "Please note that {} remains in service.", "There is a closure affecting {}.",
            "{} may not be used by visitors.", "The waiting area is located by {}.",
            "The steps are beside {}.", "Use the entry opposite {}.",
            "{} has reopened and is available for normal use.",
        ):
            yield dict(text=frame.format(noun), expected=[])
        for frame in (
            "Use the other {}.", "During this time {} can be used.",
            "In the meantime, access the other floors using {}.", "Please use nearby {}.",
            "For access, please make use of {}.", "Alternate access is available via {}.",
            "Please use {} which serves these floors.", "The detour leads to {}.",
            "For the duration of this closure, {} is available as an alternative.",
            "For access during this work {} is available for use.",
        ):
            yield dict(text=frame.format(noun), expected=ids)
