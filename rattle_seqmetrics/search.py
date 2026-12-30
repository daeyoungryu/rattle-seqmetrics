"""Dense dependency graphs and indexed, batched BM25Okapi queries."""

from __future__ import annotations

import math
import struct
from collections import Counter

from ._worker import _MAX_BYTES, InvalidInput, _send


def dependency_layers(dependencies: dict[int, set[int]]) -> list[set[int]]:
    """Group jobs by earliest runnable step, following toposort's self-edge rule.

    Supply every node as a key, including roots. IDs must be 0 through N-1.
    The limits are 100,000 jobs and 1,000,000 edges. Cycles raise ValueError.
    """
    if not isinstance(dependencies, dict):
        raise TypeError("Expected a dictionary of prerequisite sets")
    n = len(dependencies)
    if n > 100_000 or any(type(k) is not int or not 0 <= k < n for k in dependencies):
        raise ValueError("Expected dense integer IDs for at most 100000 jobs")
    if not n:
        return []
    words = []
    for job in range(n):
        parents = dependencies[job]
        if not isinstance(parents, (set, frozenset)):
            raise TypeError("Each job needs a set of prerequisites")
        if len(words) - job + len(parents) > 1_000_000:
            raise ValueError("At most 1000000 dependencies")
        if any(type(k) is not int or not 0 <= k < n for k in parents):
            raise ValueError("Prerequisite outside the graph")
        words.append(len(parents))
        words.extend(parents)
    data = bytearray(struct.pack("<IIII", 13, 1, len(words), n))
    data.extend(struct.pack(f"<{len(words)}I", *words))
    try:
        raw = _send(data)
    except InvalidInput as exc:
        raise ValueError("Circular dependency") from exc
    if len(raw) != 4 * n:
        raise RuntimeError("Unexpected dependency count")
    depths = struct.unpack(f"<{n}I", raw)
    if max(depths) >= n:
        raise RuntimeError("Invalid dependency depth")
    levels = [set() for _ in range(max(depths) + 1)]
    for job, depth in enumerate(depths):
        levels[depth].add(job)
    return levels


def _tokens(row: list[str] | tuple[str, ...]) -> None:
    if not isinstance(row, (list, tuple)) or any(not isinstance(t, str) for t in row):
        raise TypeError("Expected a list or tuple of string tokens")


class BM25Index:
    """Immutable corpus snapshot for batched BM25Okapi scoring.

    Use tokenized documents, k1=1.5, b=0.75 and epsilon=0.25. No tokenization
    or normalization is applied. Up to 100,000 documents, 100,000 distinct
    strings and 1,000,000 tokens total, with at least one token required.
    The Python index holds lengths, document frequencies and encoded postings.
    """

    def __init__(self, corpus: list[list[str]]):
        if not isinstance(corpus, (tuple, list)):
            raise TypeError("Expected a tokenized corpus")
        n = len(corpus)
        if not 1 <= n <= 100_000:
            raise ValueError("Expected 1 to 100000 documents")
        postings: dict[str, bytearray] = {}
        lengths = []
        total = 0
        for doc_id, doc in enumerate(corpus):
            _tokens(doc)
            total += len(doc)
            if total > 1_000_000:
                raise ValueError("At most 1000000 tokens")
            lengths.append(len(doc))
            for term, freq in Counter(doc).items():
                if term not in postings:
                    if len(postings) == 100_000:
                        raise ValueError("At most 100000 distinct tokens")
                    postings[term] = bytearray()
                postings[term].extend(struct.pack("<II", doc_id, freq))
        if total == 0:
            raise ValueError("Expected at least one token in the corpus")
        self._n = n
        self._lengths = struct.pack(f"<{n}I", *lengths)
        idfs = {}
        for term, pairs in postings.items():
            df = len(pairs) // 8
            idfs[term] = math.log(n - df + 0.5) - math.log(df + 0.5)
        # rank-bm25 replaces negative IDFs with epsilon times their corpus-wide mean.
        floor = 0.25 * (sum(idfs.values()) / len(idfs))
        self._records = {}
        for term, pairs in postings.items():
            weight = idfs[term] if idfs[term] >= 0 else floor
            self._records[term] = struct.pack("<Id", len(pairs) // 8, weight) + pairs

    def scores(self, queries: list[list[str]]) -> list[list[float]]:
        """Return one dense row per query in original document order.

        Up to 4,096 queries of at most 4,096 tokens each, one million scores
        and 16 MiB per request including repeated postings. Unknown tokens
        contribute zero. Repeated query terms contribute repeatedly.
        """
        if not isinstance(queries, (tuple, list)):
            raise TypeError("Expected tokenized queries")
        count = len(queries)
        if not count:
            return []
        if count > 4096 or count * self._n > 1_000_000:
            raise ValueError("Too many queries or output scores")
        request = bytearray(struct.pack("<IIII", 14, self._n + 1, 0, count))
        request.extend(self._lengths)
        start = len(request)
        for query in queries:
            _tokens(query)
            if len(query) > 4096:
                raise ValueError("Query length exceeds 4096")
            records = [self._records[t] for t in query if t in self._records]
            if len(request) + 4 + sum(map(len, records)) > _MAX_BYTES:
                raise ValueError("BM25 batch exceeds 16 MiB")
            request.extend(struct.pack("<I", len(records)))
            for record in records:
                request.extend(record)
        struct.pack_into("<I", request, 8, (len(request) - start) // 4)
        raw = _send(request)
        if len(raw) != count * self._n * 8:
            raise RuntimeError("Unexpected score count")
        return [list(row) for row in struct.iter_unpack(f"<{self._n}d", raw)]
