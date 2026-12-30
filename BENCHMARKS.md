# End-to-end benchmarks

## 0.2.0 additions

For 160 rectangles the Rattle implementation took 8.44 ms per batch in the 12-repeat run, compared with 667.61 ms for sequential MaxRectsBssf. The earlier six-repeat run showed a smaller advantage. For 35,000 graph edges the worker took 49.04 ms. NetworkX took 444.61 ms to build the graph and count triangles, or 247.02 ms to count on a graph already in memory.

For the small input in **every** comparison the reference was faster. For 100,000 integers grouped into runs of 2–5, more-itertools was faster in both runs. For a list of strict calendar dates, Python's built-in date.fromisoformat was faster than the worker. These are reasons to keep the native or Python path for those workloads.

Both runs used the same synthetic data, one warm-up and rotating method order. All measured functions start with Python values and return materialized results. Timing includes validation inside each implementation, conversion, process startup and worker I/O. Dataset construction and reference comparisons are untimed. The prebuilt graph timing excludes graph construction. Methods are compared with exact equality except for distances, with relative and absolute tolerances of 1e-12.

### Timing table

Each row shows the median of 12 repetitions. The final column uses six earlier repetitions. A ratio above 1 favors Rattle. Times cover the entire batch. The host was shared, so these are observations on specific inputs. Differences in algorithms and memory layout contribute to the measured ratios.

| Reference | Workload | Reference ms | Rattle ms | Ratio | Earlier ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| rectpack | 8 rectangles | 0.229 | 4.952 | 0.046× | 0.015× |
| rectpack | 160 rectangles | 667.613 | 8.439 | 79.115× | 45.607× |
| rainflow | 128 samples | 0.088 | 5.448 | 0.016× | 0.011× |
| rainflow | 100,000 samples | 235.422 | 151.810 | 1.551× | 1.681× |
| more-itertools | 128 integers | 0.032 | 11.197 | 0.003× | 0.004× |
| more-itertools | 100,000 integers | 113.633 | 145.151 | 0.783× | 0.853× |
| openpyxl | 128 addresses | 0.071 | 2.870 | 0.025× | 0.012× |
| openpyxl | 100,000 addresses | 571.856 | 144.709 | 3.952× | 4.574× |
| xlsxwriter | 128 cells | 0.098 | 4.051 | 0.024× | 0.011× |
| xlsxwriter | 100,000 cells | 633.857 | 191.524 | 3.310× | 2.118× |
| isodate | 128 dates | 0.156 | 3.290 | 0.047× | 0.023× |
| python-dateutil | 128 dates | 0.192 | 3.290 | 0.058× | 0.023× |
| date.fromisoformat | 128 dates | 0.012 | 3.290 | 0.004× | 0.002× |
| isodate | 50,000 dates | 307.725 | 59.873 | 5.140× | 6.527× |
| python-dateutil | 50,000 dates | 325.948 | 59.873 | 5.444× | 5.811× |
| date.fromisoformat | 50,000 dates | 15.389 | 59.873 | 0.257× | 0.315× |
| networkx-from-edges | 20 nodes, 32 edges | 0.096 | 4.633 | 0.021× | 0.022× |
| networkx-prebuilt | 20 nodes, 32 edges | 0.034 | 4.633 | 0.007× | 0.009× |
| networkx-from-edges | 1,200 nodes, 35,000 edges | 444.614 | 49.037 | 9.067× | 7.854× |
| networkx-prebuilt | 1,200 nodes, 35,000 edges | 247.019 | 49.037 | 5.037× | 4.652× |
| shapely | 1 pairs, 16 × 12 | 0.085 | 3.487 | 0.024× | 0.020× |
| python-dp | 1 pairs, 16 × 12 | 0.060 | 3.487 | 0.017× | 0.012× |
| shapely | 24 pairs, 128 × 96 | 19.506 | 13.662 | 1.428× | 1.129× |
| python-dp | 24 pairs, 128 × 96 | 492.545 | 13.662 | 36.053× | 27.392× |

### Reproduction and scope

- [First run](benchmarks/results/expanded-first.json) and [repeat run](benchmarks/results/expanded.json) include all samples, version numbers, input sizes, output counts and CPU metadata. See [the generator](benchmarks/expanded.py) and [the ranked survey](survey/README.md).
- Rectangles are inserted in input order into one bin with rotation. The timed procedure includes serializing both accepted and rejected placements. The two implementations use different strategies for eliminating contained free spaces.
- The 10⁵-element time series contains deterministic integer noise. The groups benchmark consumes all groups and their values. Real streams and lazy iteration may have substantially different costs.
- Cell conversion uses random valid coordinates. The strict date format omits time zones, offsets and partial ISO strings. Excel indexing conventions are specified in the [API overview](README.md).
- The recorded graph uses uniform, unique input edges. Orientation and marking replace repeated set intersections. A network with a very different degree distribution can have different performance.
- The two trajectory lengths differ. The Python DP is an independent reference implementation included with this project. It uses Euclidean distances per grid cell. The Shapely timing includes LineString construction. On the smooth, noisy benchmark paths all three agreed within tolerance. A separate [irregular path check](benchmarks/results/track-differences.json) found 8 differences from Shapely in 96 pairs. See [the verification notes](PROOFS.md).

```bash
python -m benchmarks.expanded --repeats 6
python -m benchmarks.expanded --repeats 12
python -m benchmarks.check_tracks
```

## Original 0.1.0 measurements

Timings are whole-batch elapsed milliseconds on a shared x86-64 Linux host with an Intel Xeon Platinum 8573C and Python 3.12.16. They reflect this machine and these synthetic pairs. Startup, framing, parsing, tokenization, validation and the conversion back to Python results are included when needed. Input generation, imports, warm-up and construction of the reusable reference scorer are outside the timer.

### Results

Each row uses the median of 12 runs per implementation after one warm-up. The final column reports the speedup from the earlier six-run experiment for comparison. Both speedups divide the Python reference median by the Rattle median. Values below one favor the Python reference. The alternate implementations are RapidFuzz for ROUGE-L and Shapely for Fréchet. Each reconstructs equivalent inputs from the same Python data. There is no length-only shortcut in the textdistance reconstruction benchmark.

| Operation | Length × pairs | Python (ms) | Rattle (ms) | Native alternative (ms) | Speedup | Earlier speedup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| rouge-score | 16 × 1 | 0.072 | 2.827 | 0.014 | 0.03× | 0.04× |
| rouge-score | 128 × 1 | 3.641 | 4.020 | 0.055 | 0.91× | 0.97× |
| rouge-score | 128 × 24 | 124.480 | 8.421 | 1.257 | 14.78× | 11.18× |
| rouge-score | 256 × 8 | 179.818 | 9.753 | 0.898 | 18.44× | 6.92× |
| textdistance | 16 × 1 | 0.228 | 2.600 | — | 0.09× | 0.10× |
| textdistance | 128 × 1 | 21.652 | 2.659 | — | 8.14× | 16.05× |
| textdistance | 128 × 24 | 474.619 | 6.605 | — | 71.86× | 70.68× |
| textdistance | 256 × 8 | 639.166 | 6.965 | — | 91.77× | 57.92× |
| frechetdist | 16 × 1 | 0.749 | 2.336 | 0.075 | 0.32× | 0.15× |
| frechetdist | 128 × 1 | 117.364 | 3.251 | 0.475 | 36.10× | 28.33× |
| frechetdist | 128 × 24 | 3489.650 | 24.888 | 23.603 | 140.21× | 179.01× |

At 128 units and 24 pairs the two runs put text reconstruction near 71–72× its reference. ROUGE-L improves over the reference while a RapidFuzz length calculation with the same tokenizer and score conversion is faster. The Fréchet result relative to Shapely changes order across the two runs. The measurements support no clear winner between those two on that workload. At 16 units and a single pair every Python reference wins in both runs.

### Reproduction

Run from the checkout after following the [build instructions](README.md).

```bash
python -m benchmarks.run --extended --repeats 6
python -m benchmarks.run --extended --repeats 12
```

- The benchmark rotates method order. It compares every result to the reference before timing using exact sequence and score equality or a 1e-12 relative and absolute tolerance on distances.
- The seed is 8675309 plus the sequence length. ROUGE-L uses edited cyclic news-style text measured in tokens. LCS uses mixed Korean, emoji and English measured in Unicode code points. Fréchet uses integers sampled along a noisy 2D track measured in points. Workload generation is in [run.py](benchmarks/run.py).
- textdistance selected its NumPy-backed table on this installation. The output metric is the chosen subsequence. RapidFuzz LCS similarity returns only its length. Fréchet compares a restricted integer algorithm with a general floating-point implementation. Differences include the algorithm, data layout, Python overhead and interprocess costs.
- A shared host showed scheduling noise. Timings include wall-clock delays, and other processes could run during measurement. Measure the target workload locally before making performance commitments.
- [First run](benchmarks/results/first.json) and [second run](benchmarks/results/repeat.json) include individual samples, versions, units, seeds and medians. No user content or external data is needed.
