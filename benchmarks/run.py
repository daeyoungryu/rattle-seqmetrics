"""Run offline from the project root with python -m benchmarks.run --repeats 6."""

import argparse
import json
import math
import platform
import random
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import shapely
import textdistance
from frechetdist import frdist
from rapidfuzz.distance import LCSseq
from rouge_score.rouge_scorer import RougeScorer

from rattle_seqmetrics import (
    frechet_batch,
    lcsseq_batch,
    rouge_l_batch,
    score_from_length,
    tokenize,
)

SEED = 8675309
SCORER = RougeScorer(["rougeL"], use_stemmer=False)
REFERENCE = (
    "The city council plans to improve public transit in 12 districts this year "
    "with new bus routes and more frequent train services during peak hours. "
    "Local residents welcomed the proposal but requested lower fares and better "
    "connections to schools hospitals and offices before the next budget review."
)
WORDS = REFERENCE.split()
CHARS = "서울역 🚄 출발 시각 08:35 | Bus 42 환승 안내 🚌 중앙로 방면 3분 지연, 다음 역 City Hall. "


def cpu_name():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            key, _, value = line.partition(":")
            if key.strip() in ("model name", "Hardware"):
                return value.strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def text_pair(rng, n, words):
    alphabet = WORDS if words else CHARS
    start = rng.randrange(len(alphabet))
    original = [alphabet[(start + i) % len(alphabet)] for i in range(n)]
    edited = [rng.choice(alphabet) if rng.random() < 0.22 else x for x in original]
    edited.pop(rng.randrange(n))
    edited.insert(rng.randrange(n), rng.choice(alphabet))
    join = (" " if words else "").join
    return join(original), join(edited)


def path_pair(rng, n):
    x, y = rng.randint(-5000, 5000), rng.randint(-5000, 5000)
    path, noisy = [], []
    for _ in range(n):
        x += rng.randint(1, 30)
        y += rng.randint(-25, 25)
        path.append((x, y))
        noisy.append((x + rng.randint(-25, 25), y + rng.randint(-25, 25)))
    return path, noisy


def rapidfuzz_rouge(target, prediction):
    a, b = tokenize(target), tokenize(prediction)
    return score_from_length(LCSseq.similarity(a, b), len(a), len(b))


def shapely_frechet(a, b):
    return float(shapely.frechet_distance(shapely.LineString(a), shapely.LineString(b)))


def per_pair(fn):
    return lambda pairs: [fn(a, b) for a, b in pairs]


# RapidFuzz's LCSseq.similarity returns a length, not the chosen subsequence.
METHODS = {
    "rougeL": {
        "rouge-score": per_pair(lambda a, b: SCORER.score(a, b)["rougeL"]),
        "rapidfuzz": per_pair(rapidfuzz_rouge),
        "rattle": rouge_l_batch,
    },
    "lcsseq": {
        "textdistance": per_pair(textdistance.lcsseq),
        "rattle": lcsseq_batch,
    },
    "frechet": {
        "frechetdist": per_pair(lambda a, b: float(frdist(a, b))),
        "shapely": per_pair(shapely_frechet),
        "rattle": frechet_batch,
    },
}


def benchmark(metric, n, count, repeats):
    rng = random.Random(SEED + n)
    pairs = [
        path_pair(rng, n)
        if metric == "frechet"
        else text_pair(rng, n, metric == "rougeL")
        for _ in range(count)
    ]
    methods = METHODS[metric]
    names = list(methods)
    # One untimed warm-up per method also checks every output against upstream.
    expected = methods[names[0]](pairs)
    for name in names[1:]:
        actual = methods[name](pairs)
        if len(actual) != count:
            raise AssertionError(f"{metric} {name} returned {len(actual)} of {count}")
        for i, (got, want) in enumerate(zip(actual, expected)):
            if metric == "frechet":
                same = math.isclose(got, want, rel_tol=1e-12, abs_tol=1e-12)
            else:
                same = got == want
            if not same:
                raise AssertionError(
                    f"{metric} {name} n={n} pair {i}: {got!r} != {want!r}"
                )

    samples = {name: [] for name in names}
    for _ in range(repeats):
        for name in names:
            run = methods[name]
            start = perf_counter_ns()
            result = run(pairs)
            elapsed = perf_counter_ns() - start
            del result
            samples[name].append(elapsed)
        names = names[1:] + names[:1]
    times = {name: median(values) for name, values in samples.items()}
    return {
        "metric": metric,
        "n": n,
        "pairs": count,
        "samples_ns": samples,
        "median_ns": times,
        "rattle_speedup_vs": {
            name: round(ns / times["rattle"], 4)
            for name, ns in times.items()
            if name != "rattle"
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=6)
    parser.add_argument(
        "--extended",
        action="store_true",
        help="Use 24 path pairs and add 8 pairs of length 256 for both text metrics",
    )
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    packages = (
        "rouge-score",
        "textdistance",
        "frechetdist",
        "numpy",
        "rapidfuzz",
        "shapely",
    )
    cases = []
    for metric in METHODS:
        batch_size = 4 if metric == "frechet" and not args.extended else 24
        sizes = [(16, 1), (128, 1), (128, batch_size)]
        if args.extended and metric != "frechet":
            sizes.append((256, 8))
        for n, count in sizes:
            cases.append(benchmark(metric, n, count, args.repeats))
    print(
        json.dumps(
            {
                "cpu": cpu_name(),
                "system": platform.system(),
                "architecture": platform.machine(),
                "python": platform.python_version(),
                "versions": {
                    **{p: version(p) for p in packages},
                    "geos": shapely.geos_version_string,
                },
                "seed": SEED,
                "warmups": 1,
                "repeats": args.repeats,
                "timing": "Whole batch, including conversions from Python inputs to Python outputs",
                "n_units": {
                    "rougeL": "tokens",
                    "lcsseq": "code points",
                    "frechet": "points",
                },
                "cases": cases,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
