"""An offline queue for elevator notices. The caller supplies publications and time."""
from heapq import heappop, heappush

import engine
import revisions


class ReviewClock:
    """One operator, ordered batches of simultaneous publications, integral UTC seconds.

    Pass an empty batch to advance the clock. Input rows use the desk's notice
    fields. Source updates win ties. Work is returned in time order and no
    route is published. Replay the history on restart.
    """
    def __init__(self):
        self._at = None
        self._visible = {}
        self._pending = {}
        self._heap = []

    def next_due(self):
        while self._heap:
            at, key = self._heap[0]
            if self._pending.get(key) == at:
                return at
            heappop(self._heap)
        return None

    def _apply(self, at, key, row, trigger, output):
        previous = self._visible.get(key)
        current, = engine.snapshot([row], at)
        changes = revisions.queue([previous] if previous else [], [current])
        output.extend(dict(change, at=at, trigger=trigger) for change in changes)
        self._visible[key] = current
        due = revisions.next_review([current], at)
        if due is None:
            self._pending.pop(key, None)
        elif self._pending.get(key) != due["at"]:
            self._pending[key] = due["at"]
            heappush(self._heap, (due["at"], key))

    def _drain(self, through, output):
        while (due := self.next_due()) is not None and due <= through:
            _, key = heappop(self._heap)
            del self._pending[key]
            self._apply(due, key, self._visible[key], "clock", output)

    def advance(self, at, publications=()):
        """Validate the entire batch before touching the previous review state."""
        if type(at) is not int or (self._at is not None and at <= self._at):
            raise ValueError("Combine simultaneous updates and advance in increasing seconds")
        batch = {}
        for notice in publications:
            if not isinstance(notice, dict):
                raise ValueError("Expected a complete notice")
            row = dict(notice)
            key = row.get("id")
            if not isinstance(key, str) or not key.strip() or key in batch:
                raise ValueError("Expected one update per alert ID")
            if not isinstance(row.get("lift"), str) or not row["lift"].strip():
                raise ValueError("Check the lift identity before scheduling")
            if type(row.get("modified")) is not int or row["modified"] != at:
                raise ValueError("Publish an update only at its source time")
            for name in ("closed", "start", "end", "impact_start", "impact_end"):
                if row.get(name) is not None and type(row[name]) is not int:
                    raise ValueError("Use whole seconds or null")
            if row.get("closed") is not None and row["closed"] > at:
                raise ValueError("Only confirmed withdrawals may be supplied")
            batch[key] = row
        output = []
        self._drain(at - 1, output)
        for key in sorted(batch):
            self._apply(at, key, batch[key], "source", output)
        self._drain(at, output)
        self._at = at
        return output


def process(stream, write):
    """Read one complete timestamp per line. Stop before emitting any part of an invalid batch."""
    import json

    def unique(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("Duplicate input key")
        return values

    clock = ReviewClock()
    for number, line in enumerate(stream, 1):
        try:
            packet = json.loads(line, object_pairs_hook=unique)
            if not isinstance(packet, dict) or set(packet) - {"at", "notices"}:
                raise ValueError("Expected a time and optional notices")
            notices = packet.get("notices", [])
            if not isinstance(notices, list):
                raise ValueError("Expected an array of notices")
            for row in notices:
                if not isinstance(row, dict) or set(row) - {
                    "modified", "id", "lift", "start", "end", "closed", "header", "text", "certainty",
                    "impact_start", "impact_end"
                } or any(k in row and not isinstance(row[k], str) for k in ("header", "text", "certainty")):
                    raise ValueError("Unexpected notice fields")
            events = clock.advance(packet.get("at"), notices)
        except (ValueError, RecursionError):
            raise ValueError(f"Invalid record on line {number}. Check fields, duplicates and ordering.") from None
        write(json.dumps(dict(events=events, next_due=clock.next_due()), separators=(",", ":")))


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdin", action="store_true", required=True, help="Local JSON lines, one batch per UTC second")
    parser.parse_args()
    try:
        process(sys.stdin, lambda s: print(s, flush=True))
    except ValueError as exc:
        parser.error(str(exc))
