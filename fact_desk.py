"""One draft edition, one independent citation decision per fact in a question."""
from citation_search import rank
from citation_watch import ReviewBook


class FactDesk(ReviewBook):
    """IDs Q, Q.1, Q.2, ... bind the decomposition to the durable review book."""

    def __init__(self, path, pools, questions, mode):
        self.groups = {}
        for parent, q in questions.items():
            if "." in parent:
                continue
            count = sum(k.startswith(parent + ".") for k in questions)
            keys = tuple(f"{parent}.{i+1}" for i in range(count))
            if (not parent or count < 2 or any(
                    k not in questions or questions[k]["station"] != q["station"]
                    for k in keys)):
                raise ValueError("Check fact sequence and station")
            self.groups[parent] = keys
        if not self.groups or sum(1+len(v) for v in self.groups.values()) != len(questions):
            raise ValueError("Missing parent question")
        for q in questions.values():
            if not isinstance(q["query"], str) or not 0 < len(q["query"].strip()) <= 2048:
                raise ValueError("Check query")
        super().__init__(path, pools, questions, mode)

    def cite(self, key, lines, token):
        if key in self.groups:
            raise ValueError("Review each fact separately")
        super().cite(key, lines, token)

    def _row(self, key):
        import json
        v = self._read(key)
        q = self.questions[key]
        docs = self.pools[q["station"]][0]
        hits, = self.db.execute("SELECT hits FROM ticket WHERE id=?", (key,)).fetchone()
        order = {}
        if hits is not None:
            ranking = rank(json.loads(hits), docs)
            for name in ("meaning", "text", "combined"):
                order[name] = [k for k in getattr(ranking, name) if k in v["available"]]
        # Keep withdrawn references in the audit history only. Even after restoration
        # the editor must cite the fact again before it appears as evidence.
        return dict(id=key, query=q["query"], token=v["token"], state=v["state"],
                    evidence=v["cited"] if v["state"] == "cited" else [], order=order)

    def review(self, parent):
        """Read the whole question and each fact at the same source revision."""
        with self._transaction():
            whole = self._row(parent)
            facts = [self._row(key) for key in self.groups[parent]]
            states = {r["state"] for r in facts}
            status = ("recheck" if "recheck" in states else "complete" if states == {"cited"}
                      else "partial" if "cited" in states else "open")
            comparison = {}
            if whole["order"] and all(r["order"] for r in facts):
                for name, ids in whole["order"].items():
                    # At most one proposal per part, no backfill if two pick the same line.
                    top = [r["order"][name][:1] for r in facts]
                    comparison[name] = dict(whole=ids[:len(facts)],
                                            split=list(dict.fromkeys(i for group in top for i in group)))
            return dict(status=status, whole=whole, facts=facts, comparison=comparison)
