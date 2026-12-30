"""Adapters for Excel formatting, calendar dates, graphs and floating-point tracks."""

from __future__ import annotations

import math
import struct
from collections.abc import Iterable, Sequence
from datetime import date
from itertools import chain

from ._worker import _MAX_BYTES, InvalidInput, _send

_DATE = struct.Struct("<HBB")
_HEADER = struct.Struct("<III")
_TRACK = struct.Struct("<d")
Path2D = Sequence[tuple[float, float]]


def _validated(request: bytearray) -> bytes:
    try:
        return _send(request)
    except InvalidInput as exc:
        raise ValueError("Invalid input for sequence engine") from exc


def _encode_pairs(items: list[tuple[int, int]]) -> bytes:
    if len(items) > 1_000_000:
        raise ValueError("At most one million pairs")
    if any(len(item) != 2 for item in items):
        raise ValueError("Expected pairs")
    try:
        return struct.pack(f"<{2 * len(items)}I", *chain.from_iterable(items))
    except (struct.error, OverflowError) as exc:
        raise ValueError("Expected pairs of unsigned integers") from exc


def parse_dates(strings: list[str]) -> list[date]:
    """Strict proleptic Gregorian calendar dates in the YYYY-MM-DD format."""
    if not strings:
        return []
    size = 11 * len(strings)
    if size + 12 > _MAX_BYTES:
        raise ValueError("Date batch exceeds 16 MiB")
    payload = "\n".join(strings).encode("ascii")
    if len(payload) != size - 1 or payload.count(b"\n") != len(strings) - 1:
        raise ValueError("Expected YYYY-MM-DD date strings")
    request = bytearray(_HEADER.pack(9, (size + 3) // 4, 0))
    request.extend(payload)
    request.append(10)
    request.extend(bytes(-size % 4))
    answer = _validated(request)
    if len(answer) != len(strings) * _DATE.size:
        raise RuntimeError("Unexpected date count")
    return [date(y, m, d) for y, m, d in _DATE.iter_unpack(answer)]


def cells_to_addresses(cells: list[tuple[int, int]]) -> list[str]:
    """Zero-based (row, column) pairs to relative Excel A1 addresses."""
    if not cells:
        return []
    payload = _encode_pairs(cells)
    request = bytearray(_HEADER.pack(10, len(payload) // 4, 0))
    request.extend(payload)
    addresses = _validated(request).decode("ascii").splitlines()
    if len(addresses) != len(cells):
        raise RuntimeError("Unexpected Excel address count")
    return addresses


def triangle_counts(n: int, edges: list[tuple[int, int]]) -> dict[int, int]:
    """Triangles per node of a simple undirected graph on vertices 0 through n-1."""
    if type(n) is not int or not 0 <= n <= 65536:
        raise ValueError("Expected 0 to 65536 nodes")
    payload = _encode_pairs(edges)
    request = bytearray(struct.pack("<IIII", 8, 1, len(payload) // 4, n))
    request.extend(payload)
    answer = _validated(request)
    if len(answer) != 4 * n:
        raise RuntimeError("Unexpected triangle count length")
    return dict(enumerate(struct.unpack(f"<{n}I", answer)))


def frechet_tracks_batch(pairs: Iterable[tuple[Path2D, Path2D]]) -> list[float]:
    """Discrete Frechet for unequal 2D paths and subpixel positions, in input units."""
    request = bytearray()
    count = 0
    for a, b in pairs:
        n, m = len(a), len(b)
        if min(n, m) < 2 or max(n, m) > 4096:
            raise ValueError("Expected 2 to 4096 two-dimensional points per path")
        if len(request) + 12 + 16 * (n + m) > _MAX_BYTES:
            raise ValueError("Path batch exceeds 16 MiB")
        request.extend(_HEADER.pack(5, 4 * n, 4 * m))
        for path in (a, b):
            if any(len(point) != 2 for point in path):
                raise ValueError("Expected two coordinates per point")
            try:
                request.extend(
                    struct.pack(f"<{2 * len(path)}d", *chain.from_iterable(path))
                )
            except (OverflowError, struct.error) as exc:
                raise ValueError("Expected real-valued 2D coordinates") from exc
        count += 1
    raw = _validated(request)
    if len(raw) != _TRACK.size * count:
        raise RuntimeError("Unexpected number of distances")
    return [math.sqrt(val) for (val,) in _TRACK.iter_unpack(raw)]
