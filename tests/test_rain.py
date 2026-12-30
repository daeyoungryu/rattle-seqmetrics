import random
from itertools import repeat

import pytest
import rainflow

from rattle_seqmetrics.rain import extract_cycles


@pytest.mark.parametrize(
    "values",
    [
        [],
        [8],
        [-2, 3],
        [5, 5],
        [1, 1, 1],
        [4, 1, 1, 1, 4, 1, 1],
        [0, 9, -6, 5, -4, 2, -1, 11],
        [-(10**9), 10**9, -(10**9), 0, 0, -(10**9)],
        [3, 3, 3, 2, 0, -3, -3, -3],
    ],
)
def test_rain_edges(values):
    assert extract_cycles(iter(values)) == list(rainflow.extract_cycles(values))


def test_rain_order_and_total_variation():
    rng = random.Random(271828)
    for n in (3, 7, 13, 64, 257, 4096):
        for bound in (1, 9, 10**9):
            samples = [rng.randint(-bound, bound) for _ in range(n)]
            cycles = extract_cycles(samples)
            assert cycles == list(rainflow.extract_cycles(samples))
            variation = sum(abs(b - a) for a, b in zip(samples, samples[1:]))
            assert (
                sum(span * int(2 * count) for span, _, count, _, _ in cycles)
                == variation
            )
            assert extract_cycles([-v for v in samples]) == [
                (span, -mean, count, i, j) for span, mean, count, i, j in cycles
            ]


def test_rain_limit():
    assert extract_cycles(repeat(7, 1_000_000)) == [(0, 7.0, 0.5, 0, 999_999)]
    with pytest.raises(ValueError):
        extract_cycles(repeat(2))


@pytest.mark.parametrize("bad", [True, 0.5, -(10**9) - 1, 10**9 + 1, "9"])
def test_rain_invalid(bad):
    with pytest.raises(ValueError):
        extract_cycles([bad])
