"""Differential and protocol tests for dependency layers and indexed BM25."""

import struct
from random import Random

import pytest
from rank_bm25 import BM25Okapi
from toposort import CircularDependencyError, toposort

from rattle_seqmetrics import search
from rattle_seqmetrics._worker import InvalidInput, _send
from rattle_seqmetrics.search import BM25Index, dependency_layers


def test_dependency_layers_and_unchanged_inputs():
    graph = {5: {5}, 0: {0, 1, 2}, 1: {2}, 2: set(), 3: {2}, 4: {0, 3}}
    before = {k: v.copy() for k, v in graph.items()}
    assert dependency_layers({}) == []
    assert (
        dependency_layers(graph) == list(toposort(graph)) == [{2, 5}, {1, 3}, {0}, {4}]
    )
    assert before == graph


def test_dependency_layers_random_relabelings():
    rng = Random(720)
    for n in [1, 3, 5, 17, 111, 240]:
        order = rng.sample(range(n), n)
        graph = {
            job: set(rng.sample(order[:i], rng.randint(0, min(i, 15))))
            for i, job in enumerate(order)
        }
        assert dependency_layers(graph) == list(toposort(graph))


def test_cycles_raise_instead_of_returning_partial_layers():
    graph = {0: set(), 1: {0, 2}, 2: {1}}
    with pytest.raises(CircularDependencyError):
        list(toposort(graph))
    with pytest.raises(ValueError, match="Circular"):
        dependency_layers(graph)


@pytest.mark.parametrize(
    "graph", [{1: set()}, {False: set()}, {0: {-1}}, {0: {1}}, {0: {0.0}}]
)
def test_bad_keys_or_dependencies(graph):
    with pytest.raises(ValueError):
        dependency_layers(graph)


def test_dependency_limits():
    with pytest.raises(TypeError):
        dependency_layers({0: []})
    with pytest.raises(ValueError):
        dependency_layers(dict.fromkeys(range(100_001), set()))
    with pytest.raises(ValueError):
        dependency_layers(dict.fromkeys(range(1001), set(range(1000))))


def _compare(corpus, queries):
    reference = BM25Okapi(corpus)
    index = BM25Index(corpus)
    actual = index.scores(queries)
    assert len(actual) == len(queries)
    for scores, query in zip(actual, queries):
        assert scores == pytest.approx(
            reference.get_scores(query).tolist(), abs=1e-12, rel=1e-12
        )
    return index


def test_scoring_repeated_unseen_and_ubiquitous_terms():
    corpus = [["서울", "서울", "지하철"], ["서울"], [], ["서울", "버스"]]
    index = _compare(
        corpus, [[], ["서울"], ["서울", "서울", "부산"], ["지하철", "버스"]]
    )
    before = index.scores([["서울"]])
    corpus[0].clear()
    assert index.scores([["서울"]]) == before
    assert index.scores([]) == []
    assert index.scores([["부산"]]) == [[0.0] * 4]
    _compare([["x"], ["x", "x"]], [["x"], ["x", "x"]])


def test_scoring_random_corpus_with_repeated_tokens():
    rng = Random(718)
    vocabulary = [str(i) for i in range(47)]
    corpus = [rng.choices(vocabulary, k=rng.randrange(64)) for _ in range(173)]
    queries = [
        rng.choices(vocabulary + ["?"] * 10, k=rng.randrange(20)) for _ in range(39)
    ]
    _compare(corpus, queries)


@pytest.mark.parametrize("corpus", [[], [[]], [[], []], [["a"] * 1_000_001]])
def test_invalid_corpus(corpus):
    with pytest.raises(ValueError):
        BM25Index(corpus)


def test_query_and_transport_limits(monkeypatch):
    with pytest.raises(TypeError):
        BM25Index(["raw document"])
    index = BM25Index([["a"]] * 256)
    with pytest.raises(TypeError):
        index.scores([[None]])
    with pytest.raises(ValueError):
        index.scores([["a"] * 4097])
    with pytest.raises(ValueError):
        index.scores([[]] * 4096)  # More than one million output scores.
    monkeypatch.setattr(search, "_MAX_BYTES", 1600)
    with pytest.raises(ValueError, match="16 MiB"):
        index.scores([["a"]])


@pytest.mark.parametrize(
    "words",
    [
        (13, 1, 1, 1, 1),  # Missing prerequisite.
        (13, 1, 2, 1, 1, 2),  # Unknown job.
        (14, 2, 1, 1, 0, 0),  # Empty corpus.
        (14, 2, 1, 1, 1, 1),  # Missing postings.
        (14, 2, 6, 1, 1, 1, 1, 0, 0, 2, 1),  # Unknown document.
        (14, 2, 6, 1, 1, 1, 1, 0, 0, 0, 2),  # More occurrences than tokens.
        (14, 2, 6, 1, 1, 1, 1, 0, 0x7FF00000, 0, 1),  # Nonfinite weight.
    ],
)
def test_reject_inconsistent_records(words):
    with pytest.raises(InvalidInput):
        _send(bytearray(struct.pack(f"<{len(words)}I", *words)))
