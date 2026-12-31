"""Keep a complete tied group together on the first read of a station draft."""
from dataclasses import dataclass
import math

import pinecone_gateway as gateway


@dataclass(frozen=True)
class Ranking:
    combined: tuple[str, ...]
    text: tuple[str, ...]
    meaning: tuple[str, ...]
    first_read: tuple[str, ...]


def rank(hits, pool):
    """Use only the original response and public pool, never relevance labels.

    This workflow asks for every candidate in one small station. Reject truncation
    rather than cutting a tie at the edge of a partial response.
    """
    if not isinstance(hits, list) or not 2 <= len(hits) == len(pool) <= 64:
        raise ValueError("Incomplete station response")
    order, scores = [], []
    channels = {"bm25": {}, "semantic": {}}
    for item in hits:
        if not isinstance(item, dict) or set(item) != {"id", "score", "ranks"}:
            raise ValueError("Unexpected search fields")
        key, value, ranks = item["id"], item["score"], item["ranks"]
        if (not isinstance(key, str) or key not in pool or key in order or
                type(value) not in (int, float) or not 0 < value <= 2 or not math.isfinite(value)
                or scores and value > scores[-1]):
            raise ValueError("Invalid candidate or fused order")
        if not isinstance(ranks, dict) or ranks.keys() != channels.keys():
            raise ValueError("Missing channel ranks")
        for method, table in channels.items():
            pos = ranks[method]
            if method == "bm25" and pos is None:
                continue
            if type(pos) is not int or not 1 <= pos <= len(pool) or pos in table:
                raise ValueError("Missing or repeated rank")
            table[pos] = key
        order.append(key)
        scores.append(value)

    def channel(table):
        if set(table) != set(range(1, len(table) + 1)):
            raise ValueError("Discontinuous ranks")
        return tuple(table[n] for n in sorted(table))

    # Scores are returned by Pinecone. Never round them or re-create an order
    # from displayed values. A tie is a reason to show evidence, not to accept it.
    shown = tuple(key for key, value in zip(order, scores) if value >= scores[1])
    return Ranking(tuple(order), channel(channels["bm25"]), channel(channels["semantic"]), shown)


def search(question, pool, source):
    """One read-only search through the existing private Sprites connector."""
    station = question["station"]
    if (set(question) != {"station", "id", "query"} or not 2 <= len(pool) <= 64 or
            not source.startswith("wide-v1-") or not 0 < len(question["query"].strip()) <= 2048 or
            any(set(doc) != {"id", "station", "text"} or doc["id"] != key or doc["station"] != station
                for key, doc in pool.items())):
        raise ValueError("Use the versioned station draft and a question without answers")
    if gateway._mode() != "hybrid":
        raise gateway.GatewayError("The station needs hybrid search")
    hits = gateway._rank_documents(question["query"], station, len(pool), pool, source, True)
    rank(hits, pool)
    return hits
