"""Excel cell coordinate batches for the bare A1 subset."""

import struct

from ._worker import InvalidInput, _send

_PAIR = struct.Struct("<II")
_HEADER = struct.Struct("<III")
_BUDGET = 16 * 1024 * 1024 - _HEADER.size


def coordinates_to_tuples(addresses: list[str]) -> list[tuple[int, int]]:
    """Decode bare A1 addresses to one-based (row, column) pairs.

    Letters are case insensitive. Rows are unpadded positive decimal integers.
    Bounds are A1 through XFD1048576. No sheets, ranges or dollar signs.
    """
    if not isinstance(addresses, list):
        raise TypeError("Expected a list of addresses")
    n = len(addresses)
    if not n:
        return []
    if n > _BUDGET // 3:
        raise ValueError("Address batch exceeds 16 MiB")
    payload = "\n".join(addresses).encode("ascii")
    if len(payload) >= _BUDGET:
        raise ValueError("Address batch exceeds 16 MiB")
    if payload.count(b"\n") != n - 1:
        raise ValueError("Unexpected newline in address")
    size = len(payload) + 1
    request = bytearray(_HEADER.pack(7, (size + 3) // 4, 0))
    request.extend(payload)
    request.append(10)
    request.extend(bytes(-size % 4))
    try:
        data = _send(request)
    except InvalidInput as exc:
        raise ValueError("Expected a bare cell address in A1:XFD1048576") from exc
    if len(data) != n * _PAIR.size:
        raise RuntimeError("Invalid number of coordinates returned")
    return list(_PAIR.iter_unpack(data))
