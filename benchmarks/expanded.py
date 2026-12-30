"""Run with python -m benchmarks.expanded --repeats 6 from the project root."""

import argparse
import json
import math
import platform
import random
from datetime import date
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import isodate
import more_itertools
import networkx as nx
import rainflow
import shapely
from dateutil.parser import isoparser
from openpyxl.utils.cell import coordinate_to_tuple
from rectpack import MaxRectsBssf
from xlsxwriter.utility import xl_rowcol_to_cell

from rattle_seqmetrics import (
    cells_to_addresses,
    consecutive_groups,
    coordinates_to_tuples,
    extract_cycles,
    frechet_tracks_batch,
    pack_rectangles,
    parse_dates,
    triangle_counts,
)

SEED = 8675309
PACKAGES = (
    "rectpack",
    "rainflow",
    "more-itertools",
    "openpyxl",
    "XlsxWriter",
    "isodate",
    "python-dateutil",
    "networkx",
    "shapely",
    "numpy",
)
# n means items, samples, nodes or path pairs, depending on the public API.
SIZES = {
    "pack_rectangles": (8, 160),
    "extract_cycles": (128, 100_000),
    "consecutive_groups": (128, 100_000),
    "coordinates_to_tuples": (128, 100_000),
    "cells_to_addresses": (128, 100_000),
    "parse_dates": (128, 50_000),
    "triangle_counts": (20, 1200),
    "frechet_tracks_batch": (1, 24),
}


def cpu_name():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            key, _, value = line.partition(":")
            if key.strip() in ("model name", "Hardware"):
                return value.strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def rectpack_layout(width, height, rectangles):
    bin_ = MaxRectsBssf(width, height, rot=True)
    result = []
    for w, h in rectangles:
        box = bin_.add_rect(w, h)
        result.append(None if box is None else (box.x, box.y, box.width, box.height))
    return result


def graph(n, edges):
    g = nx.Graph()
    g.add_nodes_from(range(n))
    g.add_edges_from(edges)
    return g


def edge_list(rng, n, count):
    edges = []
    seen = set()
    while len(edges) < count:
        u, v = rng.randrange(n), rng.randrange(n)
        edge = (min(u, v), max(u, v))
        if u != v and edge not in seen:
            seen.add(edge)
            edges.append(edge)
    return edges


def track_pair(rng, n, m):
    # Sample the same curved trajectory at different rates with subpixel noise.
    phase = rng.uniform(-math.pi, math.pi)

    def track(size):
        result = []
        for i in range(size):
            t = i / (size - 1)
            x = 640 * t + rng.uniform(-0.5, 0.5)
            y = 96 * math.sin(5 * t + phase) + rng.uniform(-0.5, 0.5)
            result.append((x, y))
        return result

    return track(n), track(m)


def python_dp(a, b):
    """Custom discrete Frechet reference with Euclidean distances at every cell."""
    previous = [0.0] + [math.inf] * len(b)
    for point in a:
        row = [math.inf]
        for j, other in enumerate(b, 1):
            predecessor = min(previous[j], previous[j - 1], row[-1])
            row.append(max(predecessor, math.dist(point, other)))
        previous = row
    return previous[-1]


def shapely_distance(a, b):
    return float(shapely.frechet_distance(shapely.LineString(a), shapely.LineString(b)))


def make_case(metric, n):
    """Prepare untimed inputs and zero-argument methods. First method is the oracle."""
    rng = random.Random(SEED + n)
    if metric == "pack_rectangles":
        side = 128 if n == 8 else 512
        rectangles = [(rng.randint(8, 64), rng.randint(8, 64)) for _ in range(n)]
        return {"bin": [side, side], "rotation": True}, {
            "rectpack": lambda: rectpack_layout(side, side, rectangles),
            "rattle": lambda: pack_rectangles(side, side, rectangles, rotation=True),
        }
    if metric == "extract_cycles":
        history = [rng.randint(-10000, 10000) for _ in range(n)]
        return {"noise_range": [-10000, 10000]}, {
            "rainflow": lambda: list(rainflow.extract_cycles(history)),
            "rattle": lambda: extract_cycles(history),
        }
    if metric == "consecutive_groups":
        values = []
        start = -n
        while len(values) < n:
            size = min(rng.randint(2, 5), n - len(values))
            values.extend(range(start, start + size))
            start += size + rng.randint(1, 4)
        return {"run_lengths": "2 to 5, final run may be shorter"}, {
            "more-itertools": lambda: list(
                map(list, more_itertools.consecutive_groups(values))
            ),
            "rattle": lambda: consecutive_groups(values),
        }
    if metric in ("coordinates_to_tuples", "cells_to_addresses"):
        cells = [(rng.randrange(1_048_576), rng.randrange(16_384)) for _ in range(n)]
        if metric == "coordinates_to_tuples":
            addresses = [xl_rowcol_to_cell(*cell) for cell in cells]
            return {"output_index_base": 1}, {
                "openpyxl": lambda: [coordinate_to_tuple(s) for s in addresses],
                "rattle": lambda: coordinates_to_tuples(addresses),
            }
        return {"input_index_base": 0}, {
            "xlsxwriter": lambda: [xl_rowcol_to_cell(*cell) for cell in cells],
            "rattle": lambda: cells_to_addresses(cells),
        }
    if metric == "parse_dates":
        iso = isoparser()
        first = date(1900, 1, 1).toordinal()
        dates = [date.fromordinal(first + i).isoformat() for i in range(n)]
        return {"format": "YYYY-MM-DD"}, {
            "isodate": lambda: [isodate.parse_date(s) for s in dates],
            "python-dateutil": lambda: [iso.parse_isodate(s) for s in dates],
            "date.fromisoformat": lambda: [date.fromisoformat(s) for s in dates],
            "rattle": lambda: parse_dates(dates),
        }
    if metric == "triangle_counts":
        edges = edge_list(rng, n, 32 if n == 20 else 35_000)
        prebuilt = graph(n, edges)
        return {"nodes": n, "edges": len(edges)}, {
            "networkx-from-edges": lambda: nx.triangles(graph(n, edges)),
            "networkx-prebuilt": lambda: nx.triangles(prebuilt),
            "rattle": lambda: triangle_counts(n, edges),
        }
    if metric == "frechet_tracks_batch":
        lengths = (16, 12) if n == 1 else (128, 96)
        pairs = [track_pair(rng, *lengths) for _ in range(n)]
        return {"pairs": n, "points_per_pair": lengths}, {
            "shapely": lambda: [shapely_distance(a, b) for a, b in pairs],
            "python-dp": lambda: [python_dp(a, b) for a, b in pairs],
            "rattle": lambda: frechet_tracks_batch(pairs),
        }
    raise ValueError(f"Unknown metric {metric}")


def check(metric, name, result, expected):
    if metric == "frechet_tracks_batch":
        matches = len(result) == len(expected) and all(
            math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-12)
            for x, y in zip(result, expected)
        )
    else:
        matches = result == expected
    if not matches:
        raise AssertionError(f"{metric} output mismatch for {name}")


def benchmark(metric, n, repeats):
    details, methods = make_case(metric, n)
    order = list(methods)
    expected = methods[order[0]]()
    for name in order[1:]:
        check(metric, name, methods[name](), expected)

    samples = {name: [] for name in methods}
    for _ in range(repeats):
        for name in order:
            run = methods[name]
            start = perf_counter_ns()
            result = run()
            elapsed = perf_counter_ns() - start
            check(metric, name, result, expected)
            del result
            samples[name].append(elapsed)
        order = order[1:] + order[:1]

    times = {name: median(ns) for name, ns in samples.items()}
    return {
        "metric": metric,
        "n": n,
        **details,
        "outputs": len(expected),
        "samples_ns": samples,
        "median_ns": times,
        "rattle_speedup_vs": {
            name: round(ns / times["rattle"], 6)
            for name, ns in times.items()
            if name != "rattle"
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=6)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    report = {
        "cpu": cpu_name(),
        "system": platform.system(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "versions": {
            **{p: version(p) for p in PACKAGES},
            "geos": shapely.geos_version_string,
        },
        "seed": SEED,
        "warmups": 1,
        "repeats": args.repeats,
        "timing": "Whole batch from Python inputs to materialized results, including worker startup. Data generation and validation of outputs are untimed.",
        "order": "Rotate methods by one position after each round.",
        "correctness": "Check every result against the first method. Use relative and absolute tolerance 1e-12 for tracks and exact equality elsewhere.",
        "notes": {
            "rattle_speedup_vs": "Reference median divided by Rattle median. Below 1 means Rattle was slower.",
            "networkx-prebuilt": "Reuses an existing graph. Both networkx-from-edges and Rattle start with a Python edge list.",
            "python-dp": "Custom pure Python discrete Frechet reference using math.dist per cell. Shapely includes LineString construction.",
        },
        "cases": [
            benchmark(metric, n, args.repeats)
            for metric, sizes in SIZES.items()
            for n in sizes
        ],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
