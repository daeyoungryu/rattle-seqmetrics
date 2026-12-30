"""Reproduce the independent path comparison without assuming one GEOS version."""

import json
import math
from random import Random

import shapely

from benchmarks.expanded import python_dp, shapely_distance
from rattle_seqmetrics import frechet_tracks_batch


def main():
    rng = Random(712)

    def path():
        return [
            (rng.uniform(-320, 320), rng.uniform(-240, 240))
            for _ in range(rng.randint(2, 24))
        ]

    pairs = [(path(), path()) for _ in range(96)]
    actual = frechet_tracks_batch(pairs)
    differences = []
    for idx, ((a, b), observed) in enumerate(zip(pairs, actual, strict=True)):
        expected = python_dp(a, b)
        geos = shapely_distance(a, b)
        if not math.isclose(observed, expected, rel_tol=1e-13):
            raise AssertionError(f"Python and worker distance disagree at {idx}")
        if not math.isclose(observed, geos, rel_tol=1e-13):
            differences.append(
                dict(
                    pair=idx,
                    sizes=[len(a), len(b)],
                    worker=observed,
                    python_dp=expected,
                    shapely=geos,
                )
            )
    print(
        json.dumps(
            {
                "seed": 712,
                "samples": len(pairs),
                "relative_tolerance": 1e-13,
                "shapely": shapely.__version__,
                "geos": shapely.geos_version_string,
                "worker_matches_python": len(actual),
                "different_from_shapely": differences,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
