# Screening 1,500 PyPI projects for batch processing

Eight operations from ranks 301–1,500 have a compact input, a repeatable calculation and a reference function we can check. See [three-way timings](../benchmarks/THREE-WAY.md) for all eight selected tasks. Speed depends on the batch size, input distribution and installed reference version.

| Rank | Project | November 2026 downloads | Operation to compare |
| ---: | --- | ---: | --- |
| 362 | [semver](https://python-semver.readthedocs.io/en/latest/usage/compare-versions.html) | 79,053,765 | Compare numeric release triples, excluding prerelease and build tags. |
| 487 | [NLTK](https://www.nltk.org/api/nltk.metrics.distance.html) | 48,691,221 | Compute unit-cost edit distance without transpositions. |
| 535 | [qrcode](https://github.com/lincolnloop/python-qrcode/blob/main/qrcode/util.py) | 42,357,173 | Score the mask penalty of each precomputed QR matrix. |
| 929 | [natsort](https://natsort.readthedocs.io/en/stable/api.html) | 17,316,483 | Order ASCII letter prefixes with one decimal suffix. |
| 1,096 | [toposort](https://pypi.org/project/toposort/) | 13,312,167 | Produce dependency layers for graphs with dense integer IDs. |
| 1,213 | [geopy](https://geopy.readthedocs.io/en/stable/#geopy.distance.great_circle) | 11,306,340 | Measure great-circle distances between pairs on a sphere. |
| 1,307 | [rank-bm25](https://github.com/dorianbrown/rank_bm25) | 9,736,438 | Score tokenized queries with BM25Okapi on a fixed index. |
| 1,462 | [python-stdnum](https://github.com/arthurdejong/python-stdnum/blob/master/stdnum/luhn.py) | 7,883,161 | Check Luhn digits in batches of synthetic decimal strings. |

## Decisions

The [initial review](README.md) used the first 300 projects in a [pinned download snapshot](https://raw.githubusercontent.com/hugovk/top-pypi-packages/59933253cae12571f75535600e0cbfe39f02562b/top-pypi-packages-30-days.min.json). This extension uses the next 1,200 records in the same order. Each project gets one screening decision. Downloads include repeated installations and indirect dependencies. They do not measure use of a specific function.

| Decision | 1–300 | 301–1,500 | Total |
| --- | ---: | ---: | ---: |
| Select a defined task for benchmarking | 5 | 8 | 13 |
| Review an operation with unresolved requirements | 8 | 5 | 13 |
| Defer pending workload evidence | 258 | 1,117 | 1,375 |
| Exclude from this study | 29 | 70 | 99 |
| **All** | **300** | **1,200** | **1,500** |

This is a desk assessment based on project purpose and the kinds of work a standalone process can accept. [The code](expand.py) lists projects by name and records one main reason per group. The 1,117 deferrals cover I/O (238), runtime state (204), parsing and transformations (167), tools (151), native backends (135), support packages (119), specialized workloads (57) and layout (46). These judgments do not establish a bottleneck or the absence of an existing Rattle port. The counts describe screening decisions, so secondary comparisons in other experiments do not change them.

Five new candidates need more work. **pfzy** and **fuzzywuzzy** require agreement on output ordering or matching backend. **geographiclib** needs accuracy checks for ellipsoidal geodesics distinct from the spherical experiment above. **compressed-rtf** needs bounds on expanded data and incomplete-stream tests. **korean-lunar-calendar** needs calendar data provenance and tests for historical cutovers and leap months.

## Reproduce the combined CSV

Run from the repository root with Python 3.10 or later. The standard-library script checks the snapshot digest, reuses the original 300 rows and verifies that the new groups cover exactly ranks 301–1,500. With no output path it prints counts only. Choose an unused output path to save all 1,500 rows.

```sh
python survey/expand.py --output top1500.csv
# Equivalent offline run using the pinned JSON
python survey/expand.py --snapshot /path/to/top-pypi-packages-30-days.min.json --output offline.csv
```

The combined UTF-8 CSV with LF line endings has SHA-256 `b40f23fdb790058787e6da598b91fd6e3caa6953ddfabc54b415dd9e8b28bdfe`.
