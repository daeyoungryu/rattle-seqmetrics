"""Compatibility, geometry and protocol checks for the ordered packing worker."""

import random
import struct

import pytest
from rectpack import MaxRectsBssf

from rattle_seqmetrics import _send
from rattle_seqmetrics.packing import pack_rectangles


def _reference(width, height, items, rotation):
    bin_ = MaxRectsBssf(width, height, rot=rotation)
    result = []
    for w, h in items:
        pos = bin_.add_rect(w, h)
        result.append(None if pos is None else (pos.x, pos.y, pos.width, pos.height))
    return result


def _check_geometry(width, height, items, rotation, placements):
    occupied = set()
    for (w, h), box in zip(items, placements, strict=True):
        if box is None:
            continue
        x, y, u, v = box
        assert (w, h) == (u, v) or (rotation and (w, h) == (v, u))
        assert 0 <= x < x + u <= width
        assert 0 <= y < y + v <= height
        for i in range(x, x + u):
            for j in range(y, y + v):
                assert (i, j) not in occupied
                occupied.add((i, j))


@pytest.mark.parametrize("rotation", [False, True])
def test_differential_and_independent_occupancy(rotation):
    rng = random.Random(173)
    for _ in range(16):
        width = rng.randint(10, 48)
        height = rng.randint(10, 48)
        items = [(rng.randint(1, 12), rng.randint(1, 12)) for _ in range(64)]
        answer = pack_rectangles(width, height, iter(items), rotation=rotation)
        assert answer == _reference(width, height, items, rotation)
        _check_geometry(width, height, items, rotation, answer)


def test_ties():
    # The second square fits both free spaces equally well. Right comes first.
    assert pack_rectangles(5, 5, [(2, 2), (2, 2)]) == [(0, 0, 2, 2), (2, 0, 2, 2)]
    # Unrotated in the upper space beats an equally good rotation on the right.
    assert pack_rectangles(5, 5, [(2, 2), (1, 3)]) == [(0, 0, 2, 2), (0, 2, 1, 3)]


def test_rotation_and_skipped_items():
    items = [(5, 5), (3, 2), (2, 1)]
    assert pack_rectangles(2, 3, items) == [None, (0, 0, 2, 3), None]
    assert pack_rectangles(2, 3, items, rotation=False) == [None, None, (0, 0, 2, 1)]


def test_limits():
    assert pack_rectangles(1, 1, []) == []
    assert pack_rectangles(32767, 32767, [(32767, 32767)]) == [(0, 0, 32767, 32767)]
    assert pack_rectangles(4096, 1, [(1, 1)] * 4096) == [
        (i, 0, 1, 1) for i in range(4096)
    ]


@pytest.mark.parametrize(
    "args",
    [
        (0, 1, []),
        (1, 32768, []),
        (True, 1, []),
        (1, 1, [(1.0, 1)]),
        (1, 1, [(0, 1)]),
        (1, 1, [(1, 32768)]),
        (1, 1, [(1, 1, 1)]),
        (1, 1, [(1, 1)] * 4097),
    ],
)
def test_invalid_dimensions(args):
    with pytest.raises(ValueError):
        pack_rectangles(*args)


def test_invalid_rotation():
    with pytest.raises(ValueError):
        pack_rectangles(2, 3, [], rotation=1)


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ((1, 1), (1, 1)),
        ((1, 1, 2), (1, 1)),
        ((0, 1, 1), (1, 1)),
        ((1, 32768, 1), (1, 1)),
        ((1, 1, 1), (1,)),
        ((1, 1, 1), (1, 1, 0, 1)),
        ((1, 1, 1), (32768, 1)),
    ],
)
def test_invalid_wire_record(a, b):
    words = (3, len(a), len(b), *a, *b)
    request = bytearray(struct.pack(f"<{len(words)}I", *words))
    with pytest.raises(RuntimeError, match="exit code 2"):
        _send(request)
