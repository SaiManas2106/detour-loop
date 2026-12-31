"""Private review queue for one immutable edition of an editor's station drafts.

A ranking proposes evidence. Only a separate editor action can record a citation.
Withdrawing a source operates on those citations even if the connector is down.
"""
from collections import defaultdict
from contextlib import contextmanager
import hashlib
import json
import sqlite3

from citation_search import rank


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class ReviewBook:
    def __init__(self, path, pools, questions, mode):
        if mode not in ("recorded", "sprite"):
            raise ValueError("Choose a private run or a replay")
        self.pools, self.questions = pools, questions
        owners = {}
        for station, (docs, source) in pools.items():
            for key, d in docs.items():
                if key in owners or d["station"] != station or key != d["id"]:
                    raise ValueError("Crossed source identity")
                owners[key] = station
        for key, q in questions.items():
            if set(q) != {"id", "query", "station"} or key != q["id"] or q["station"] not in pools:
                raise ValueError("The review book accepts unlabeled questions only")
        self.db = sqlite3.connect(path, isolation_level=None, timeout=5)
        try:
            self.db.executescript("""
                PRAGMA foreign_keys=ON;
                CREATE TABLE IF NOT EXISTS edition (signature TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS source (
                    id TEXT PRIMARY KEY, station TEXT, version INTEGER DEFAULT 0, active INTEGER DEFAULT 1);
                CREATE TABLE IF NOT EXISTS ticket (
                    id TEXT PRIMARY KEY, hits TEXT, version INTEGER DEFAULT 0, state TEXT DEFAULT 'open');
                CREATE TABLE IF NOT EXISTS citation (
                    ticket TEXT REFERENCES ticket(id), line TEXT REFERENCES source(id),
                    PRIMARY KEY(ticket,line));
                CREATE INDEX IF NOT EXISTS by_source ON citation(line);
                CREATE TABLE IF NOT EXISTS event (
                    id TEXT PRIMARY KEY, line TEXT, previous INTEGER, active INTEGER);
            """)
            with self._transaction():
                tag = digest([mode, pools, questions])
                prior = self.db.execute("SELECT signature FROM edition").fetchall()
                if not prior:
                    self.db.execute("INSERT INTO edition VALUES (?)", (tag,))
                    self.db.executemany("INSERT INTO source(id,station) VALUES (?,?)", owners.items())
                    self.db.executemany("INSERT INTO ticket(id) VALUES (?)", ((i,) for i in questions))
                elif prior != [(tag,)]:
                    raise ValueError("Edition, questions or run mode changed. Use a new book.")
        except Exception:
            self.close()
            raise

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def retrieve(self, key, lookup):
        """Keep valid, complete searches only. Never hold a write lock over the network."""
        q = self.questions[key]
        docs, source = self.pools[q["station"]]
        cached, = self.db.execute("SELECT hits FROM ticket WHERE id=?", (key,)).fetchone()
        if cached is not None:
            hits = json.loads(cached)
            rank(hits, docs)
            return "reused", hits
        hits = lookup(q, docs, source)
        rank(hits, docs)
        with self._transaction():
            count = self.db.execute("UPDATE ticket SET hits=?,version=version+1 WHERE id=? AND hits IS NULL",
                                    (json.dumps(hits), key)).rowcount
            if count != 1:
                raise ValueError("A concurrent lookup won. Reload the evidence.")
        return "loaded", hits

    def _read(self, key):
        q = self.questions[key]
        hits, version, state = self.db.execute(
            "SELECT hits, version, state FROM ticket WHERE id=?", (key,)).fetchone()
        citations = [r[0] for r in self.db.execute(
            "SELECT line FROM citation WHERE ticket=? ORDER BY line", (key,))]
        sources = self.db.execute("SELECT id,version,active FROM source WHERE station=? ORDER BY id",
                                  (q["station"],)).fetchall()
        available = [i for i, _, active in sources if active]
        opened = ()
        if hits:
            opened = rank(json.loads(hits), self.pools[q["station"]][0]).first_read
        return dict(state=state, revision=version, cited=citations, available=available,
                    first_read=[s for s in opened if s in available],
                    token=digest([key, q, version, state, citations, sources, hits,
                                  self.db.execute("SELECT signature FROM edition").fetchone()]))

    def view(self, key):
        with self._transaction():
            return self._read(key)

    def cite(self, key, lines, token):
        """Record manual choices from anywhere in the current draft. Never approves travel."""
        with self._transaction():
            current = self._read(key)
            if token != current["token"]:
                raise ValueError("Stale review")
            if (not isinstance(lines, (list, tuple)) or not lines or len(set(lines)) != len(lines)
                    or not set(lines) <= set(current["available"])):
                raise ValueError("Cite distinct current lines at this station")
            self.db.execute("DELETE FROM citation WHERE ticket=?", (key,))
            self.db.executemany("INSERT INTO citation VALUES (?,?)", ((key, line) for line in lines))
            self.db.execute("UPDATE ticket SET state='cited', version=version+1 WHERE id=?", (key,))

    def source_version(self, line):
        row = self.db.execute("SELECT version FROM source WHERE id=?", (line,)).fetchone()
        if not row:
            raise ValueError("Unknown draft line")
        return row[0]

    def event(self, event_id, line, previous, active):
        """Apply one ordered withdrawal or restoration. No silent reinstatement."""
        if (not isinstance(event_id, str) or not event_id or type(active) is not bool
                or type(previous) is not int or previous < 0):
            raise ValueError("Invalid source event")
        with self._transaction():
            prior = self.db.execute("SELECT line,previous,active FROM event WHERE id=?", (event_id,)).fetchone()
            if prior:
                if prior != (line, previous, active):
                    raise ValueError("Reused event identity")
                return []
            changed = self.db.execute(
                "UPDATE source SET active=?,version=version+1 WHERE id=? AND version=? AND active!=?",
                (active, line, previous, active)).rowcount
            if changed != 1:
                raise ValueError("Unknown, out-of-order or redundant event")
            self.db.execute("INSERT INTO event VALUES (?,?,?,?)", (event_id, line, previous, active))
            if active:
                return []
            affected = [r[0] for r in self.db.execute(
                """SELECT t.id FROM ticket t JOIN citation c ON t.id=c.ticket
                   WHERE c.line=? AND t.state='cited' ORDER BY t.id""", (line,))]
            self.db.executemany("UPDATE ticket SET state='recheck',version=version+1 WHERE id=?",
                                ((key,) for key in affected))
            return affected

    def pending(self):
        rows = self.db.execute("""SELECT t.id, s.id, s.active FROM ticket t JOIN citation c ON t.id=c.ticket
                                  JOIN source s ON s.id=c.line WHERE t.state='recheck' ORDER BY t.id,s.id""")
        affected = defaultdict(list)
        for key, line, active in rows:
            missing = affected[key]
            if not active:
                missing.append(line)
        return dict(affected)
