"""Public API checks for dates, graph triangles, A1 addresses and 2D tracks."""

from bisect import bisect_left
from datetime import date
from itertools import combinations
from math import dist
from random import Random

import networkx as nx
import pytest
from dateutil.parser import isoparser
from shapely import LineString, frechet_distance
from xlsxwriter.utility import xl_rowcol_to_cell

from rattle_seqmetrics import (
    cells_to_addresses,
    coordinates_to_tuples,
    frechet_tracks_batch,
    parse_dates,
    triangle_counts,
)


def test_calendar_boundaries_and_random_days():
    assert parse_dates([]) == []
    expected = [
        date.min,
        date(4, 2, 29),
        date(100, 3, 1),
        date(400, 2, 29),
        date(1582, 10, 10),
        date(1900, 2, 28),
        date(2000, 2, 29),
        date(2024, 2, 29),
        date(2100, 3, 1),
        date.max,
        date.min,
    ]
    rng = Random(718)
    expected.extend(
        date.fromordinal(rng.randint(1, date.max.toordinal())) for _ in range(2048)
    )
    strings = [day.isoformat() for day in expected]
    iso = isoparser()
    assert parse_dates(strings) == expected == [iso.parse_isodate(s) for s in strings]


@pytest.mark.parametrize(
    "invalid",
    [
        "",
        "0000-01-01",
        "10000-01-01",
        "1900-02-29",
        "2100-02-29",
        "2023-02-29",
        "2024-02-30",
        "2024-04-31",
        "2024-13-01",
        "2024-00-01",
        "2024-01-00",
        "2024/02/29",
        "2024-2-29",
        "20240229",
        "2024-W09-4",
        "2024-02-29T00:00",
        "2024-02-29 ",
        "2024-02-2\n",
        "2024-０２-29",
        "2024-02-2\x00",
    ],
)
def test_calendar_rejects_invalid_member(invalid):
    with pytest.raises(ValueError):
        parse_dates(["2020-01-01", invalid, "2020-01-02"])


def test_date_lengths_cannot_compensate_across_rows():
    with pytest.raises(ValueError):
        parse_dates(["2024-02-2", "92024-02-29"])


def test_simple_graph_semantics():
    assert triangle_counts(0, []) == {}
    edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 0), (2, 2), (0, 1), (1, 0)]
    assert triangle_counts(5, edges) == {0: 2, 1: 1, 2: 2, 3: 1, 4: 0}
    clique = list(combinations(range(12), 2))
    assert triangle_counts(12, clique) == dict.fromkeys(range(12), 55)


def test_triangle_counts_against_networkx():
    rng = Random(104)
    for n, size in [(1, 8), (4, 0), (9, 56), (54, 204), (80, 2000)]:
        edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(size)]
        graph = nx.Graph()
        graph.add_nodes_from(range(n))
        graph.add_edges_from(edges)
        result = triangle_counts(n, edges)
        assert result == nx.triangles(graph)
        assert sum(result.values()) % 3 == 0


def test_triangle_limits_and_isolates():
    edges = [(65535, 2), (2, 0), (0, 65535)]
    counts = triangle_counts(65536, edges)
    assert len(counts) == 65536
    assert {k: v for k, v in counts.items() if v} == {0: 1, 2: 1, 65535: 1}
    with pytest.raises(ValueError):
        triangle_counts(2, [(0, 1)] * 1_000_001)


@pytest.mark.parametrize(
    "n,edges",
    [
        (-1, []),
        (65537, []),
        (1.0, []),
        (0, [(0, 0)]),
        (3, [(0, 3)]),
        (3, [(-1, 1)]),
        (3, [(1.5, 2)]),
        (3, [(1,)]),
        (3, [(0, 1, 2)]),
    ],
)
def test_triangle_invalid_inputs(n, edges):
    with pytest.raises(ValueError):
        triangle_counts(n, edges)


def test_relative_addresses_and_one_based_inverse():
    assert cells_to_addresses([]) == []
    cells = [(0, 0), (8, 25), (9, 26), (98, 701), (99, 702), (1048575, 16383), (0, 0)]
    assert cells_to_addresses(cells) == [
        "A1",
        "Z9",
        "AA10",
        "ZZ99",
        "AAA100",
        "XFD1048576",
        "A1",
    ]
    rng = Random(610)
    cells.extend((rng.randrange(1048576), col) for col in range(16384))
    addresses = cells_to_addresses(cells)
    assert addresses == [xl_rowcol_to_cell(r, c) for r, c in cells]
    assert coordinates_to_tuples(addresses) == [(r + 1, c + 1) for r, c in cells]


@pytest.mark.parametrize(
    "bad",
    [(-1, 0), (0, -1), (1048576, 0), (0, 16384), (1.5, 2), (1,), (1, 2, 3)],
)
def test_invalid_cell_in_batch(bad):
    with pytest.raises(ValueError):
        cells_to_addresses([(0, 0), bad, (3, 2)])


def test_track_distances_against_shapely():
    assert frechet_tracks_batch([]) == []
    rng = Random(713)

    def track(n):
        return [(40.0 * i, rng.uniform(-24, 24)) for i in range(n)]

    pairs = [(track(rng.randint(2, 24)), track(rng.randint(2, 24))) for _ in range(96)]
    expected = [frechet_distance(LineString(a), LineString(b)) for a, b in pairs]
    assert frechet_tracks_batch(pairs) == pytest.approx(expected, rel=1e-13)
    assert frechet_tracks_batch([(b, a) for a, b in pairs]) == pytest.approx(
        expected, rel=1e-13
    )


def _reachable_distance(a, b):
    """Find the first distance threshold allowing a monotone path across the grid."""
    grid = {(i, j): dist(x, y) for i, x in enumerate(a) for j, y in enumerate(b)}
    end = len(a) - 1, len(b) - 1

    def reachable(limit):
        pending = [(0, 0)]
        visited = set()
        while pending:
            cell = pending.pop()
            if cell in visited or cell not in grid or grid[cell] > limit:
                continue
            if cell == end:
                return True
            visited.add(cell)
            i, j = cell
            pending.extend([(i + 1, j), (i, j + 1), (i + 1, j + 1)])
        return False

    thresholds = sorted(set(grid.values()))
    return thresholds[bisect_left(thresholds, True, key=reachable)]


def test_irregular_tracks_against_threshold_search():
    # GEOS 3.14.1 disagreed with the grid oracle on 8 of these paths.
    # Preserve the entire irregular corpus independently of GEOS version.
    rng = Random(712)

    def track(n):
        return [(rng.uniform(-320, 320), rng.uniform(-240, 240)) for _ in range(n)]

    pairs = [(track(rng.randint(2, 24)), track(rng.randint(2, 24))) for _ in range(96)]
    expected = [_reachable_distance(a, b) for a, b in pairs]
    assert frechet_tracks_batch(pairs) == pytest.approx(expected, rel=1e-13)
    assert frechet_tracks_batch([(b, a) for a, b in pairs]) == pytest.approx(
        expected, rel=1e-13
    )


def test_track_waiting_extremes_and_max_size():
    a = [(-0.25, 0.0), (0.5, 1.0)]
    b = [a[0]] * 4095 + [a[1]]
    low = [(-1e9, 0.0)] * 2
    high = [(1e9, -0.0)] * 3
    assert frechet_tracks_batch([(a, b), (a, a[::-1]), (low, high)]) == [0.0, 1.25, 2e9]


@pytest.mark.parametrize(
    "invalid",
    [
        [],
        [(0, 0)],
        [(0, 0)] * 4097,
        [(0, 0, 1)] * 2,
        [(float("nan"), 0)] * 2,
        [(0, float("inf"))] * 2,
        [(-1e9 - 0.5, 0)] * 2,
        [(0, 1e9 + 0.5)] * 2,
        [("0", 1)] * 2,
    ],
    ids=["empty", "short", "long", "3d", "nan", "infinite", "low", "high", "string"],
)
def test_invalid_track(invalid):
    valid = [(0.0, 0.0), (0.2, 0.7)]
    with pytest.raises(ValueError):
        frechet_tracks_batch([(valid, valid), (invalid, valid)])
