"""Integer rainflow counting with one worker call per input history."""

import struct
from collections.abc import Iterable
from itertools import islice

from ._worker import _send

_SHIFT = 1_000_000_000
_MAX_SAMPLES = 1_000_000
_CYCLE = struct.Struct("<III")


def extract_cycles(
    samples: Iterable[int],
) -> list[tuple[int, float, float, int, int]]:
    """Return (range, mean, count, start, end) in rainflow extraction order.

    Accept at most one million Python integers between -10**9 and 10**9.
    The result is materialized, including any residual half cycles.
    """
    values = list(islice(samples, _MAX_SAMPLES + 1))
    n = len(values)
    if n > _MAX_SAMPLES:
        raise ValueError("At most 1000000 samples")
    shifted = []
    for v in values:
        if type(v) is not int or not -_SHIFT <= v <= _SHIFT:
            raise ValueError("Samples must be integers in [-1000000000, 1000000000]")
        shifted.append(v + _SHIFT)
    if n < 2:
        return []
    request = bytearray(struct.pack("<III", 4, n, 0))
    request.extend(struct.pack(f"<{n}I", *shifted))
    del shifted
    data = _send(request)
    if not data or len(data) % _CYCLE.size or len(data) > (n - 1) * _CYCLE.size:
        raise RuntimeError("Invalid cycle data size")
    cycles = []
    for i, j, halves in _CYCLE.iter_unpack(data):
        if not i < j < n or halves not in (1, 2):
            raise RuntimeError("Invalid cycle indices or count")
        x, y = values[i], values[j]
        cycles.append((abs(x - y), (x + y) * 0.5, halves * 0.5, i, j))
    return cycles
