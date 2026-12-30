"""Check restricted sorting, spherical geometry and decimal checksums."""

import random

import pytest
from geopy.distance import great_circle
from natsort import natsorted
from semver import Version
from stdnum.luhn import is_valid

from rattle_seqmetrics.batch import (
    great_circle_km,
    natural_labels,
    sort_releases,
    valid_check_digits,
)


def test_stable_sorting():
    rng = random.Random(5)
    labels = ["a001", "a1", "a01", "abcdefgh999999999", "ABC0", "AA1", "A12"]
    labels += [
        rng.choice(("p", "Z", "item", "aA")) + f"{rng.randrange(100):03d}"
        for _ in range(2500)
    ]
    assert natural_labels(labels) == natsorted(labels)
    releases = ["0.0.0", "999999999.1.0", "2.10.1", "2.9.12", "2.9.12"]
    releases += [
        f"{rng.randrange(3)}.{rng.randrange(100)}.{rng.randrange(10)}"
        for _ in range(2000)
    ]
    assert sort_releases(releases) == sorted(releases, key=Version.parse)


def test_distance():
    rng = random.Random(300)
    pairs = [
        ((0, 0), (0, 180)),
        ((90, 0), (90, 30)),
        ((12, 180), (12, -180)),
        ((-90, 0), (89.9999999, 0)),
    ]
    points = [(rng.uniform(-90, 90), rng.uniform(-180, 180)) for i in range(1001)]
    pairs.extend(zip(points, points[1:]))
    assert great_circle_km(pairs) == pytest.approx(
        [great_circle(a, b).km for a, b in pairs], rel=1e-12, abs=1e-9
    )


def test_digit_lengths():
    rng = random.Random(623)
    rows = [str(i) for i in range(1000)] + [
        "".join(rng.choices("0123456789", k=n)) for n in range(1, 129)
    ]
    assert valid_check_digits(rows) == list(map(is_valid, rows))


@pytest.mark.parametrize(
    "fn", [valid_check_digits, natural_labels, sort_releases, great_circle_km]
)
def test_empty(fn):
    assert fn([]) == []


@pytest.mark.parametrize(
    "fn,bad",
    [
        (
            natural_labels,
            ["a", "aa0x", "11", "a1b2", "é9", "a1234567890", "Z" * 9 + "0", "x\n2", ""],
        ),
        (
            sort_releases,
            ["1.01.2", "1.2", "3.4.5.", ".2.3", "1.2.3-a", "1.2.3+b", "0.1.1234567890"],
        ),
        (valid_check_digits, ["9" * 129, "x", "９", "", "12\x00", "1\n2"]),
        (
            great_circle_km,
            [
                ((91, 0), (0, 1)),
                ((0, -181), (0, 0)),
                ((float("nan"), 0), (0, 0)),
                ((0, 0), (1, 2, 3)),
            ],
        ),
    ],
)
def test_invalid(fn, bad):
    for item in bad:
        with pytest.raises(ValueError):
            fn([item])
