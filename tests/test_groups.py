"""Compare materialized run boundaries and reject malformed worker replies."""

import random
import struct

import pytest
from more_itertools import consecutive_groups as reference_groups

from rattle_seqmetrics import _send
from rattle_seqmetrics.groups import consecutive_groups


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([], []),
        ((7,), [[7]]),
        ((-2, -1, 0, 0, 1, -1, 2), [[-2, -1, 0], [0, 1], [-1], [2]]),
        ([3, 2, 1, 0], [[3], [2], [1], [0]]),
        ([1, 2, 4, 5, 5, 5], [[1, 2], [4, 5], [5], [5]]),
        (
            [-(10**9), -(10**9) + 1, 10**9 - 1, 10**9, -(10**9)],
            [[-(10**9), -(10**9) + 1], [10**9 - 1, 10**9], [-(10**9)]],
        ),
    ],
)
def test_consecutive_groups(values, expected):
    assert consecutive_groups(values) == expected
    assert expected == list(map(list, reference_groups(values)))


def test_group_boundaries():
    rng = random.Random(659)
    values = [0]
    for _ in range(10_000):
        values.append(values[-1] + rng.choice([1, 1, 1, 0, -1, 2]))
    result = consecutive_groups(values)
    assert result == list(map(list, reference_groups(values)))
    assert [x for group in result for x in group] == values
    for group in result:
        assert group == list(range(group[0], group[0] + len(group)))
    for left, right in zip(result, result[1:]):
        assert left[-1] + 1 != right[0]


@pytest.mark.parametrize("bad", [True, 1.0, "1", -(10**9) - 1, 10**9 + 1])
def test_invalid_sample(bad):
    with pytest.raises(ValueError):
        consecutive_groups([0, bad])


def test_too_many_inputs():
    with pytest.raises(ValueError):
        consecutive_groups([1] * 1_000_001)


def test_bad_wire_value():
    request = bytearray(struct.pack("<4I", 6, 1, 0, 2_000_000_001))
    with pytest.raises(RuntimeError, match="exit code 2"):
        _send(request)


@pytest.mark.parametrize(
    "data", [b"", b"\x02", struct.pack("<II", 1, 1), struct.pack("<I", 3)]
)
def test_malformed_reply(monkeypatch, data):
    monkeypatch.setattr("rattle_seqmetrics.groups._send", lambda request: data)
    with pytest.raises(RuntimeError):
        consecutive_groups([0, 1])
