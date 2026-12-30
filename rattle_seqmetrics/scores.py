"""Unit-cost Unicode edit distances and QR mask penalties."""

from __future__ import annotations

import struct
from collections.abc import Iterable, Sequence

from ._worker import _MAX_BYTES, InvalidInput, _send

_HEADER = struct.Struct("<III")
_QR_HEADER = struct.Struct("<IIII")


def _scores(request: bytearray, count: int) -> list[int]:
    try:
        raw = _send(request)
    except InvalidInput as exc:
        raise ValueError("Invalid text or QR matrix") from exc
    if len(raw) != count * 4:
        raise RuntimeError("Unexpected score count")
    return list(struct.unpack(f"<{count}I", raw))


def edit_distance_batch(pairs: Iterable[tuple[str, str]]) -> list[int]:
    """Unit-cost Levenshtein distances on code points, without transpositions."""
    request = bytearray()
    count = 0
    cells = 0
    for a, b in pairs:
        if not isinstance(a, str) or not isinstance(b, str):
            raise TypeError("Expected string pairs")
        n, m = len(a), len(b)
        if max(n, m) > 4096:
            raise ValueError("At most 4096 code points per string")
        cells += n * m
        if cells > 128 * 1024 * 1024:
            raise ValueError("Split the batch to reduce edit distance work")
        if len(request) + _HEADER.size + 4 * (n + m) > _MAX_BYTES:
            raise ValueError("Edit batch exceeds 16 MiB")
        request.extend(_HEADER.pack(11, n, m))
        request.extend(a.encode("utf-32-le", "surrogatepass"))
        request.extend(b.encode("utf-32-le", "surrogatepass"))
        count += 1
    return _scores(request, count)


def qr_penalties_batch(matrices: Iterable[Sequence[Sequence[int]]]) -> list[int]:
    """Score precomputed square QR masks, sides 1–177, using 0/1 or bool modules."""
    request = bytearray()
    count = 0
    for grid in matrices:
        n = len(grid)
        if not 1 <= n <= 177:
            raise ValueError("QR matrix sides must be in 1..177")
        # Pack four modules per little-endian word. The worker checks 0/1.
        words = (n * n + 3) // 4
        if len(request) + _QR_HEADER.size + 4 * words > _MAX_BYTES:
            raise ValueError("QR batch exceeds 16 MiB")
        request.extend(_QR_HEADER.pack(12, 1, words, n))
        for row in grid:
            if len(row) != n:
                raise ValueError("Expected a square matrix")
            encoded = bytes(row)
            if len(encoded) != n:
                raise ValueError("Expected one byte per QR module")
            request.extend(encoded)
        request.extend(bytes(4 * words - n * n))
        count += 1
    return _scores(request, count)
