"""Independent threshold search and differential tests for discrete Frechet."""

from math import dist
from random import Random

import pytest

from rattle_seqmetrics import frechet_batch


def _oracle(a, b):
    # The answer is the smallest leash length for which the end is reachable.
    # Flood the allowed cells at each candidate length on these tiny grids.
    costs = {(i, j): dist(p, q) for i, p in enumerate(a) for j, q in enumerate(b)}
    end = (len(a) - 1, len(b) - 1)
    for limit in sorted(set(costs.values())):
        todo = [(0, 0)]
        seen = set()
        while todo:
            cell = todo.pop()
            if cell in seen or cell not in costs or costs[cell] > limit:
                continue
            if cell == end:
                return limit
            seen.add(cell)
            i, j = cell
            todo.extend([(i + 1, j), (i, j + 1), (i + 1, j + 1)])
    raise AssertionError("No path at the maximum leash length")


def _pairs():
    rng = Random(271828)
    for n in range(2, 9):
        for _ in range(12):
            a = [(rng.randrange(-8, 9), rng.randrange(-8, 9)) for _ in range(n)]
            b = [(rng.randrange(-8, 9), rng.randrange(-8, 9)) for _ in range(n)]
            yield a, b


def test_flood_fill_oracle():
    pairs = list(_pairs())
    expected = [_oracle(a, b) for a, b in pairs]
    assert frechet_batch(pairs) == pytest.approx(expected, rel=1e-14)
    assert frechet_batch([(b, a) for a, b in pairs]) == pytest.approx(
        expected, rel=1e-14
    )


def test_reference_package():
    from frechetdist import frdist

    pairs = list(_pairs())
    assert frechet_batch(pairs) == pytest.approx([frdist(*p) for p in pairs], rel=1e-14)


def test_waiting_reversal_extremes_and_identity():
    path = [(0, 0), (3, 4), (3, 4)]
    delayed = [(0, 0), (0, 0), (3, 4)]
    low = [(-20000, -20000)] * 2
    high = [(20000, 20000)] * 2
    pairs = [(path, delayed), (path, path[::-1]), (low, high), (path, path)]
    assert frechet_batch(pairs) == pytest.approx(
        [0, 5, dist(low[0], high[0]), 0], rel=1e-14
    )


def test_long_path():
    a = [(i, -i) for i in range(4096)]
    b = [(i + 3, 4 - i) for i in range(4096)]
    assert frechet_batch([(a, b)]) == [5.0]


@pytest.mark.parametrize(
    "invalid",
    [
        ([], []),
        ([(0, 0)], [(0, 0)]),
        ([(0, 0)] * 2, [(0, 0)] * 3),
        ([(0, 0)] * 4097, [(0, 0)] * 4097),
        ([(20001, 0)] * 2, [(0, 0)] * 2),
        ([(0, 0)] * 2, [(0, -20001)] * 2),
        ([(0, 0)] * 2, [(1.5, 0)] * 2),
        ([(0, 0)] * 2, [(1, 2, 3)] * 2),
    ],
)
def test_invalid_curves(invalid):
    with pytest.raises(ValueError):
        frechet_batch([invalid])
