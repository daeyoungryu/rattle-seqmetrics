"""Batch sorting, spherical distances and check digits on constrained inputs."""

from __future__ import annotations

import struct
from itertools import chain

from ._worker import _MAX_BYTES, InvalidInput, _send


def _call(op, count, data):
    if count > 500_000 or len(data) + 16 > _MAX_BYTES:
        raise ValueError("At most 500000 items, 16 MiB including framing")
    raw = bytearray(struct.pack("<4I", op, 1, (len(data) + 3) // 4, count))
    raw.extend(data)
    raw.extend(bytes(-len(data) % 4))
    try:
        return _send(raw)
    except InvalidInput as exc:
        raise ValueError("Value outside the supported format or range") from exc


def _strings(op, items):
    if not isinstance(items, (list, tuple)):
        raise TypeError("Expected a list or tuple of strings")
    if not items:
        return b""
    if len(items) > 500_000 or sum(map(len, items)) + len(items) + 16 > _MAX_BYTES:
        raise ValueError("String batch too large")
    data = ("\n".join(items) + "\n").encode("ascii")
    if data.count(b"\n") != len(items) or b"\0" in data:
        raise ValueError("Control characters in input")
    return _call(op, len(items), data)


def _ordered(op, items):
    result = _strings(op, items)
    if len(result) != 4 * len(items):
        raise RuntimeError("Invalid index count")
    return [items[i] for i in struct.unpack(f"<{len(items)}I", result)]


def natural_labels(items: list[str]) -> list[str]:
    """Stable sort of 1–8 ASCII letters and a 1–9 digit decimal suffix."""
    return _ordered(15, items)


def sort_releases(items: list[str]) -> list[str]:
    """Stable SemVer order of releases X.Y.Z, 1–9 digits each, no padding."""
    return _ordered(16, items)


def great_circle_km(pairs) -> list[float]:
    """Spherical km between (lat, lon) pairs in degrees. Radius 6371.009 km."""
    n = len(pairs)
    if not n:
        return []
    if n > 500_000 or any(
        len(pair) != 2 or any(len(p) != 2 for p in pair) for pair in pairs
    ):
        raise ValueError("Expected at most 500000 pairs of 2D locations")
    flat = chain.from_iterable(chain.from_iterable(pairs))
    data = struct.pack(f"<{4 * n}d", *flat)
    result = _call(17, n, data)
    if len(result) != 8 * n:
        raise RuntimeError("Invalid distance count")
    return list(struct.unpack(f"<{n}d", result))


def valid_check_digits(items: list[str]) -> list[bool]:
    """Luhn validity of decimal strings with 1–128 ASCII digits."""
    result = _strings(18, items)
    if len(result) != len(items):
        raise RuntimeError("Invalid check digit count")
    return list(map(bool, result))
