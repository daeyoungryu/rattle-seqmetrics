"""Batch Python adapters for a local, compiled Rattle sequence engine."""

from __future__ import annotations

import math
import re
import struct
from collections.abc import Callable, Iterable, Sequence
from typing import NamedTuple

from ._worker import _MAX_BYTES, _send
from ._worker import _engine as _engine
from .batch import great_circle_km, natural_labels, sort_releases, valid_check_digits
from .cells import coordinates_to_tuples
from .extra import (
    cells_to_addresses,
    frechet_tracks_batch,
    parse_dates,
    triangle_counts,
)
from .groups import consecutive_groups
from .packing import pack_rectangles
from .rain import extract_cycles
from .scores import edit_distance_batch, qr_penalties_batch
from .search import BM25Index, dependency_layers

__all__ = [
    "BM25Index",
    "Score",
    "cells_to_addresses",
    "consecutive_groups",
    "coordinates_to_tuples",
    "dependency_layers",
    "edit_distance_batch",
    "extract_cycles",
    "frechet_batch",
    "frechet_tracks_batch",
    "great_circle_km",
    "lcs_length_batch",
    "lcsseq_batch",
    "natural_labels",
    "pack_rectangles",
    "parse_dates",
    "qr_penalties_batch",
    "rouge_l_batch",
    "score_from_length",
    "sort_releases",
    "tokenize",
    "triangle_counts",
    "valid_check_digits",
]

_LIMIT = 4096
_HEADER = struct.Struct("<III")
_WORD = struct.Struct("<I")
_TERMS = re.compile("[a-z0-9]+")
TextPairs = Iterable[tuple[str, str]]
Curve = Sequence[tuple[int, int]]


class Score(NamedTuple):
    precision: float
    recall: float
    fmeasure: float


def tokenize(text: str) -> list[str]:
    """Match rouge-score 0.1.2 default English tokenization without stemming."""
    return _TERMS.findall(text.lower())


def score_from_length(common: int, target: int, prediction: int) -> Score:
    """Convert an LCS length and two token counts to ROUGE-L scores."""
    if not 0 <= common <= min(target, prediction):
        raise ValueError("Inconsistent LCS and token counts")
    if not target or not prediction:
        return Score(0.0, 0.0, 0.0)
    p, r = common / prediction, common / target
    return Score(p, r, 2 * p * r / (p + r) if common else 0.0)


def _counts(request: bytearray, count: int) -> tuple[int, ...]:
    result = _send(request)
    if len(result) != 4 * count:
        raise RuntimeError("Wrong result size from Rattle worker")
    return struct.unpack(f"<{count}I", result)


def _header(request: bytearray, op: int, n: int, m: int) -> None:
    if max(n, m) > (_LIMIT * 2 if op == 2 else _LIMIT):
        raise ValueError("At most 4096 items per sequence")
    if len(request) + _HEADER.size + 4 * (n + m) > _MAX_BYTES:
        raise ValueError("Request exceeds 16 MiB, use smaller batches")
    request.extend(_HEADER.pack(op, n, m))


def _texts(a: str, b: str) -> None:
    if not isinstance(a, str) or not isinstance(b, str):
        raise TypeError("Expected pairs of strings")


def rouge_l_batch(
    pairs: TextPairs, *, tokenizer: Callable[[str], Sequence[str]] = tokenize
) -> list[Score]:
    """Return ROUGE-L for ordered (target, prediction) pairs."""
    request = bytearray()
    counts = []
    for a, b in pairs:
        _texts(a, b)
        x, y = tokenizer(a), tokenizer(b)
        n, m = len(x), len(y)
        _header(request, 0, n, m)
        counts.append((n, m))
        ids: dict[str, int] = {}
        for tokens in (x, y):
            values = [ids.setdefault(t, len(ids)) for t in tokens]
            request.extend(struct.pack(f"<{len(tokens)}I", *values))
    lengths = _counts(request, len(counts))
    return [
        score_from_length(k, n, m) for k, (n, m) in zip(lengths, counts, strict=True)
    ]


def _strings(pairs: TextPairs, op: int) -> tuple[bytearray, list[int]]:
    request = bytearray()
    limits = []
    for a, b in pairs:
        _texts(a, b)
        _header(request, op, len(a), len(b))
        request.extend(a.encode("utf-32-le", "surrogatepass"))
        request.extend(b.encode("utf-32-le", "surrogatepass"))
        limits.append(min(len(a), len(b)))
    return request, limits


def lcs_length_batch(pairs: TextPairs) -> list[int]:
    """Compute textdistance.lcsseq.similarity for pairs of strings."""
    request, limits = _strings(pairs, 0)
    return list(_counts(request, len(limits)))


def lcsseq_batch(pairs: TextPairs) -> list[str]:
    """Reconstruct textdistance.lcsseq strings including its choice on ties."""
    request, limits = _strings(pairs, 1)
    data = _send(request)
    answers = []
    pos = 0
    for limit in limits:
        if len(data) < pos + 4:
            raise RuntimeError("Missing subsequence length")
        size = _WORD.unpack_from(data, pos)[0]
        pos += 4
        end = pos + size * 4
        if size > limit or end > len(data):
            raise RuntimeError("Invalid subsequence size")
        answers.append(data[pos:end].decode("utf-32-le", "surrogatepass"))
        pos = end
    if pos != len(data):
        raise RuntimeError("Unexpected trailing results")
    return answers


def _curve(request: bytearray, path: Curve) -> None:
    words = []
    for x, y in path:
        if (
            type(x) is not int
            or type(y) is not int
            or not -20000 <= x <= 20000
            or not -20000 <= y <= 20000
        ):
            raise ValueError("Use integer coordinates in [-20000, 20000]")
        words.extend((x + 20000, y + 20000))
    request.extend(struct.pack(f"<{len(path) * 2}I", *words))


def frechet_batch(pairs: Iterable[tuple[Curve, Curve]]) -> list[float]:
    """Discrete Euclidean Frechet distance for equal-length integer 2D paths."""
    request = bytearray()
    count = 0
    for a, b in pairs:
        if len(a) < 2 or len(a) != len(b):
            raise ValueError("Paths must have equal length and at least two points")
        _header(request, 2, 2 * len(a), 2 * len(b))
        _curve(request, a)
        _curve(request, b)
        count += 1
    return [math.sqrt(v) for v in _counts(request, count)]
