"""Local historical watch. A repeated check can reuse a mark only on unchanged evidence."""
import sqlite3

import desk
import engine
import revisions


class LocalWatch:
    """One historical stream per station. The caller supplies monotonically ordered checks."""

    def __init__(self, path=":memory:"):
        self.reader = engine.InstructionCache()
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute("""CREATE TABLE IF NOT EXISTS watch_reviews (
            station TEXT NOT NULL, seq INTEGER NOT NULL, evidence TEXT NOT NULL,
            first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, checked INTEGER NOT NULL,
            PRIMARY KEY (station, seq))""")

    def close(self):
        self.db.close()

    def check(self, station, at, decision=None):
        """Acknowledge this observation, never publish. A stale save leaves new work open."""
        if not isinstance(station, str) or station not in engine.CASES or type(at) is not int:
            raise ValueError("Choose a recorded station and a whole UTC second")
        times = engine.CASES[station]["times"]
        if not times[0] <= at <= times[-1]:
            raise ValueError("Outside this station's historical window")
        if decision is not None and (not isinstance(decision, dict) or set(decision) != {"checked", "version"}
                                     or type(decision["checked"]) is not bool
                                     or not isinstance(decision["version"], str)):
            raise ValueError("A mark needs a version and a boolean choice")
        with self.db:
            # Serialize readers across processes before comparing a version or updating a mark.
            self.db.execute("BEGIN IMMEDIATE")
            last = self.db.execute(
                "SELECT seq,evidence,first_seen,last_seen,checked FROM watch_reviews "
                "WHERE station=? ORDER BY seq DESC LIMIT 1", (station,)).fetchone()
            if last and at < last[3]:
                raise ValueError("Cannot rewind a running watch")
            result, drafts, leads, mode = desk.assess(station, at, self.reader)
            # Strip only the observation second. Publication times, states, source wording,
            # draft contents, matches and actions all remain part of the decision.
            evidence = desk.fingerprint([station, {k: v for k, v in result.items() if k != "at"}, drafts, leads])
            changed = not last or last[1] != evidence
            if changed:
                seq, since, checked = (last[0] + 1 if last else 1), at, False
                self.db.execute("INSERT INTO watch_reviews VALUES (?,?,?,?,?,0)",
                                (station, seq, evidence, at, at))
            else:
                seq, since, checked = last[0], last[2], bool(last[4])
            # A change followed by a reversion must still require another decision.
            version = f"watch-{seq}-{evidence}"
            stale = decision is not None and decision["version"] != version
            if decision is not None and not stale:
                checked = decision["checked"]
            self.db.execute("UPDATE watch_reviews SET last_seen=?,checked=? WHERE station=? AND seq=?",
                            (at, int(checked), station, seq))
        if stale:
            raise ValueError("Evidence changed. Review the current watch before saving")
        title, why = desk.actions(result)
        return dict(result, station=station, version=version, checked=checked, changed=changed,
                    since=since, drafts=drafts, additional_review=leads, connector=mode,
                    title=title, why=why, next_review=revisions.next_review(result["notices"], at))
