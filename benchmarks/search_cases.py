"""Dependency waves and BM25 scoring on prebuilt indexes."""

from random import Random

from rank_bm25 import BM25Okapi
from toposort import toposort

from rattle_seqmetrics.search import BM25Index, dependency_layers


def cases():
    # 32 jobs per wave. Every job after the first wave depends on two
    # distinct jobs in the previous wave, with wraparound inside that wave.
    for n in (8, 2560):
        width = min(32, n // 4)
        graph = {
            i: set()
            if i < width
            else {
                i - width,
                (i // width - 1) * width + (i + 1) % width,
            }
            for i in range(n)
        }
        yield (
            "toposort",
            n,
            lambda g=graph: list(toposort(g)),
            lambda g=graph: dependency_layers(g),
        )

    # Index construction is outside both timings. All query results include
    # dense materialization, with a common term in one quarter of the queries.
    for n, count in [(16, 1), (4096, 24)]:
        rng = Random(711)
        vocab = [f"t{i}" for i in range(1024)]
        docs = [
            ["common", *rng.choices(vocab, k=rng.randrange(16, 49))] for _ in range(n)
        ]
        queries = [rng.choices(vocab, k=8) for _ in range(count)]
        for query in queries[::4]:
            query[0] = "common"
        reference = BM25Okapi(docs)
        index = BM25Index(docs)
        yield (
            "rank-bm25",
            n,
            lambda ref=reference, q=queries: [ref.get_scores(x).tolist() for x in q],
            lambda db=index, q=queries: db.scores(q),
        )
