"""Reproduce the three-way end-to-end comparison from a clean project root."""

import argparse
import hashlib
import itertools
import json
import math
import os
import platform
import random
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import semver
import textdistance
from geopy.distance import great_circle
from natsort import natsorted
from rapidfuzz.distance import LCSseq
from stdnum.luhn import is_valid

import rattle_seqmetrics as rs

from . import expanded, run, scores_cases, search_cases

ROOT = Path(__file__).resolve().parents[1]
ENGINES = {
    "rust": ROOT / "build/rust-control/worker",
    "rattle": ROOT / "rattle_seqmetrics/_seqmetrics",
}
KEY = "RATTLE_SEQMETRICS_BIN"
ORDER = list(itertools.permutations(["python", "rust", "rattle"]))
METHOD = {
    "rougeL": "rouge_l_batch",
    "lcsseq": "lcsseq_batch",
    "length": "lcs_length_batch",
    "frechet": "frechet_batch",
}
NEW = {
    "nltk": (
        "edit_distance_batch",
        "1 pair of 16 characters",
        "16 pairs of 128 characters",
    ),
    "qrcode": ("qr_penalties_batch", "1 matrix of 21 x 21", "32 matrices of 97 x 97"),
    "toposort": ("dependency_layers", "8 jobs, 4 waves", "2,560 jobs, 80 waves"),
    "rank-bm25": (
        "BM25Index.scores",
        "16 documents, 1 query",
        "4,096 documents, 24 queries",
    ),
}


def tasks():
    # Match all 0.1 input sizes and add a separate length-only operation.
    for metric, name in METHOD.items():
        for n, k in [(16, 1), (128, 1), (128, 24), (256, 8)]:
            if n == 256 and metric == "frechet":
                continue
            rng = random.Random(run.SEED + n)
            pairs = [
                run.path_pair(rng, n)
                if metric == "frechet"
                else run.text_pair(rng, n, metric == "rougeL")
                for _ in range(k)
            ]
            methods = (
                {
                    "textdistance": run.per_pair(textdistance.lcsseq.similarity),
                    "rapidfuzz": run.per_pair(LCSseq.similarity),
                    "rattle": rs.lcs_length_batch,
                }
                if metric == "length"
                else run.METHODS[metric]
            )
            size = "small" if n == 16 else "large" if k == 24 else "middle"
            unit = {"frechet": "points", "rougeL": "tokens"}.get(metric, "characters")
            yield (
                name,
                size,
                f"{k} x {n} {unit} per side",
                {key: (lambda f=f, p=pairs: f(p)) for key, f in methods.items()},
            )
    for name, sizes in expanded.SIZES.items():
        for n, size in zip(sizes, ("small", "large"), strict=True):
            details, methods = expanded.make_case(name, n)
            if name == "frechet_tracks_batch":
                # Python DP as the primary oracle; retain Shapely as a native control.
                methods = {"python-dp": methods["python-dp"], **methods}
            detail = f"{n:,} items"
            if name == "triangle_counts":
                detail = f"{n:,} nodes, {details['edges']:,} edges"
            if name == "frechet_tracks_batch":
                a, b = details["points_per_pair"]
                detail = f"{n} pairs of {a} and {b} points"
            yield name, size, detail, methods
    for ref, n, oracle, worker in itertools.chain(
        scores_cases.cases(), search_cases.cases()
    ):
        name, small, large = NEW[ref]
        tiny = n <= 16 if ref == "rank-bm25" else n < 16
        methods = {ref: oracle, "rattle": worker}
        if ref == "nltk":
            # Reuse the exact pair list by binding it in the case generator.
            methods["rapidfuzz"] = scores_cases.native_control(n)
        yield name, "small" if tiny else "large", small if tiny else large, methods
    for size, scale in [("small", 1), ("large", 1000)]:
        rng = random.Random(7110)
        items = [
            rng.choice(["stage", "file", "Job", "job", "a", "aa"])
            + str(rng.randrange(99999)).zfill(rng.randrange(1, 7))
            for _ in range(50 * scale)
        ]
        yield (
            "natural_labels",
            size,
            f"{len(items):,} labels",
            {
                "natsort": lambda x=items: natsorted(x),
                "rattle": lambda x=items: rs.natural_labels(x),
            },
        )
        releases = [
            f"{rng.randrange(16)}.{rng.randrange(80)}.{rng.randrange(1200)}"
            for _ in range(10 * scale)
        ]
        yield (
            "sort_releases",
            size,
            f"{len(releases):,} X.Y.Z strings",
            {
                "semver": lambda x=releases: sorted(x, key=semver.Version.parse),
                "tuple-key": lambda x=releases: sorted(
                    x, key=lambda s: tuple(map(int, s.split(".")))
                ),
                "rattle": lambda x=releases: rs.sort_releases(x),
            },
        )

        def point():
            return (rng.uniform(-90, 90), rng.uniform(-180, 180))

        coords = [(point(), point()) for _ in range(16 * scale)]
        yield (
            "great_circle_km",
            size,
            f"{len(coords):,} location pairs",
            {
                "geopy": lambda x=coords: [great_circle(a, b).km for a, b in x],
                "rattle": lambda x=coords: rs.great_circle_km(x),
            },
        )
        codes = ["".join(rng.choices("0123456789", k=10)) for _ in range(50 * scale)]
        yield (
            "valid_check_digits",
            size,
            f"{len(codes):,} synthetic codes",
            {
                "python-stdnum": lambda x=codes: list(map(is_valid, x)),
                "rattle": lambda x=codes: rs.valid_check_digits(x),
            },
        )


def validate(metric, name, actual, expected):
    if metric in {
        "frechet_batch",
        "frechet_tracks_batch",
        "great_circle_km",
        "BM25Index.scores",
    }:
        tol = 1e-9 if metric == "great_circle_km" else 1e-12

        def equivalent(row, ref):
            return len(row) == len(ref) and all(
                math.isclose(a, b, rel_tol=1e-12, abs_tol=tol)
                for a, b in zip(row, ref, strict=True)
            )

        if metric == "BM25Index.scores":
            matched = len(actual) == len(expected) and all(
                equivalent(a, b) for a, b in zip(actual, expected, strict=True)
            )
        else:
            matched = equivalent(actual, expected)
    else:
        matched = actual == expected
    if not matched:
        raise AssertionError(f"{metric} produced different results for {name}")


def measure(metric, size, workload, methods, blocks):
    ref = next(iter(methods))
    calls = {
        "python": methods[ref],
        "rust": methods["rattle"],
        "rattle": methods["rattle"],
    }
    others = {k: v for k, v in methods.items() if k not in (ref, "rattle")}
    calls.update(others)
    samples = {k: [] for k in calls}

    def invoke(key):
        if key in ENGINES:
            os.environ[KEY] = str(ENGINES[key])
        fn = calls[key]
        start = perf_counter_ns()
        got = fn()
        elapsed = perf_counter_ns() - start
        return got, elapsed

    expected = methods[ref]()
    for key in calls:
        if key != "python":
            validate(metric, key, invoke(key)[0], expected)
    for block in range(blocks):
        # Each backend occupies each position twice per block.
        order = ORDER if block % 2 == 0 else reversed(ORDER)
        for perm in order:
            for key in (*perm, *others):
                result, ns = invoke(key)
                validate(metric, key, result, expected)
                samples[key].append(ns)
                del result
    return {
        "metric": metric,
        "reference": ref,
        "size": size,
        "workload": workload,
        "samples_ns": samples,
    }


def qualifies(samples, key):
    for i in range(0, len(samples[key]), 6):
        py = median(samples["python"][i : i + 6])
        worker = median(samples[key][i : i + 6])
        if py < 2 * worker or py - worker < 10_000_000:
            return False
    return True


def markdown(data):
    print("# Python, Rust and checked Rattle on the same batches\n")
    print(
        "Each number is the median elapsed time in milliseconds across 12 calls, including input conversion, worker startup, transfer and output conversion. The times exclude setup of inputs and indexes. The two workers use the same algorithms, transport and Python adapters. The Rust build removes the Rattle annotations and compiles the executable statements with rustc. The Python column measures the named API with its normal dependencies, which may use native code.\n"
    )
    print(
        "A pass requires both a 2× speedup and 10 ms saved against the primary reference on the medians of **each** block of six calls. Every timed result was checked. The rule measures practical gains on these inputs. It is not a statistical significance test.\n"
    )
    print(
        "For each task, large is the main batch selected before timing. Rust / Rattle above one means the Rattle worker was faster. [Samples and versions](results/three-way.json) · [Inputs and checks](compare.py) · [Scope and reproduction](../README.md)\n"
    )
    for size, title in [
        ("large", "Main batches"),
        ("small", "Small calls"),
        ("middle", "Additional text and path cases"),
    ]:
        print(f"## {title}\n")
        print(
            "| Operation | Reference | Workload | Python ms | Rust ms | Rattle ms | Python / Rust | Python / Rattle | Rust / Rattle | Pass |"
        )
        print("|---|---|---|---:|---:|---:|---:|---:|---:|---|")
        for row in data["cases"]:
            if row["size"] != size:
                continue
            s = row["samples_ns"]
            p, u, t = (median(s[k]) / 1e6 for k in ("python", "rust", "rattle"))
            passed = (
                ", ".join(k for k in ("Rust", "Rattle") if qualifies(s, k.lower()))
                or "—"
            )
            print(
                f"| {row['metric']} | {row['reference']} | {row['workload']} | {p:.3f} | {u:.3f} | {t:.3f} | {p / u:.2f} | {p / t:.2f} | {u / t:.3f} | {passed} |"
            )
        print()
    print("## Other controls on the main batches\n")
    print(
        "| Operation | Alternative | Alternative ms | Rust ms | Rattle ms | Alternative / Rattle |"
    )
    print("|---|---|---:|---:|---:|---:|")
    for row in data["cases"]:
        if row["size"] != "large":
            continue
        s = row["samples_ns"]
        for key in s:
            if key in ("python", "rust", "rattle"):
                continue
            alt, u, t = (median(s[k]) / 1e6 for k in (key, "rust", "rattle"))
            print(
                f"| {row['metric']} | {key} | {alt:.3f} | {u:.3f} | {t:.3f} | {alt / t:.2f} |"
            )
    print(
        "\nRapidFuzz and Shapely use native algorithms. The tuple key handles only the valid numeric version triples in this workload. The prebuilt NetworkX control excludes constructing the graph. Strict ISO dates admit a specialized standard library implementation. The two Fréchet comparisons use different coordinate types and references. See the [known Shapely discrepancies](../PROOFS.md) on additional irregular tracks."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--markdown", type=Path, help="Render an existing JSON run as Markdown"
    )
    parser.add_argument(
        "--smoke", action="store_true", help="One block of six for a quick check"
    )
    args = parser.parse_args()
    if args.markdown:
        data = json.loads(args.markdown.read_text())
        if data["blocks"] != 2 or data["calls_per_block"] != 6:
            parser.error("Render the full two-block report, not a smoke test")
        markdown(data)
        return
    blocks = 1 if args.smoke else 2
    deps = (ROOT / "requirements-test.txt").read_text().splitlines()
    report = {
        "cpu": expanded.cpu_name(),
        "machine": platform.machine(),
        "system": platform.system(),
        "python": platform.python_version(),
        "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "rattle": "3237c1496bb7566637d2bacf51c67d8c984d4e56",
        "sha256": {
            k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in ENGINES.items()
        },
        "versions": {
            k: version(k) for k in (d.split("==")[0] for d in deps if "==" in d)
        },
        "warmups": 1,
        "blocks": blocks,
        "calls_per_block": 6,
        "order": ORDER,
        "reverse_second": True,
        "cases": [],
    }
    if report["sha256"]["rust"] == report["sha256"]["rattle"]:
        raise ValueError("Identical executables")
    old = os.environ.get(KEY)
    try:
        for task in tasks():
            row = measure(*task, blocks)
            report["cases"].append(row)
            print(
                row["metric"],
                row["size"],
                {k: round(median(v) / 1e6, 3) for k, v in row["samples_ns"].items()},
                file=sys.stderr,
                flush=True,
            )
    finally:
        if old is None:
            os.environ.pop(KEY, None)
        else:
            os.environ[KEY] = old
    print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
