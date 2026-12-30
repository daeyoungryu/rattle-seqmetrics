# rattle-seqmetrics

A Python interface to a local, compiled [Rattle](https://github.com/anthropics/rattle) worker for batch calculations. The runtime uses only the standard library and one worker process per nonempty call. The worker targets **Linux x86-64 with AVX2**. This is an experimental project for trusted local data.

[Python, Rust and Rattle timings](benchmarks/THREE-WAY.md) · [1,500-project screen](survey/extended.md) · [Proof scope](PROOFS.md) · [Previous timings](BENCHMARKS.md)

## Version 0.3.0

The comparison covers 20 operations at small and large sizes, plus seven intermediate cases. Each implementation receives the same data. The Python references include libraries with native dependencies. Rust and Rattle use the same Python wrappers and start a fresh executable on each nonempty call. This measures what a Python caller waits for. Algorithm choice, linking, input conversion and process startup all affect the results.

### Findings for the bundled run

On the large batches, Rust and Rattle each met the 2× and 10 ms thresholds against the selected Python reference in 18 of 20 tasks. The two exceptions were cycle counting and consecutive grouping. On the smallest calls Python won all 20 comparisons. Rattle had a lower pooled median than Rust on 19 large cases. Neither worker cleared both practical thresholds against the other on any large case.

One detail matters when reading the table. For address-to-tuple conversion the Rust block ratios were 2.64× and 2.41× while the ratio of the pooled medians was 1.92×. The median of pooled observations can differ from the medians within blocks. The pass column uses the two blocks.

A faster Python option can change the decision. The RapidFuzz comparisons for edit distance, ROUGE-L and LCS length and the built-in ISO date parser beat both workers on the tested large batches. The first two Fréchet implementations have very different Python baselines. Check [other controls](benchmarks/THREE-WAY.md#other-controls-on-the-main-batches) when choosing a backend.

### Eight new batch operations

| Python API | Reference | Supported scope |
| --- | --- | --- |
| `edit_distance_batch(pairs)` | NLTK edit_distance | Unit costs, no transpositions. At most 4,096 code points per string and 134,217,728 DP cells per batch. |
| `qr_penalties_batch(matrices)` | qrcode.util.lost_point | Precomputed square boolean or 0/1 matrices up to 177 modules per side. Returns a penalty for each. |
| `dependency_layers(dependencies)` | toposort | Dictionary of prerequisite sets with IDs 0 through N−1. Self-edges ignored, cycles raise ValueError. Up to 100,000 jobs and one million edges. |
| `BM25Index(docs).scores(queries)` | rank-bm25 BM25Okapi | Tokenized documents and queries. Default weights, at most 100,000 documents, 1 million tokens and 1 million output scores. Both indexes are prepared outside timing. |
| `natural_labels(labels)` | natsort | Stable, case-sensitive sorting of 1–8 ASCII letters followed by 1–9 decimal digits. |
| `sort_releases(versions)` | semver | Stable order of release triples X.Y.Z, with 1–9 digits per component and no leading zeroes except 0 itself. |
| `great_circle_km(pairs)` | geopy.great_circle | Pairs of (latitude, longitude) in degrees in the ranges ±90 and ±180. Spherical distance with radius 6371.009 km. |
| `valid_check_digits(strings)` | python-stdnum Luhn | One boolean per string of 1–128 ASCII digits. Benchmark data is synthetic. |

The last four operations accept at most 500,000 items. All calls must fit a 16 MiB request. The [survey generator](survey/expand.py) reproduces the list of projects and screening reasons. The project implements selected operations only.

```python
from rattle_seqmetrics import dependency_layers, edit_distance_batch, natural_labels

assert dependency_layers({0: set(), 1: {0}, 2: {0}}) == [{0}, {1, 2}]
assert edit_distance_batch([("kitten", "sitting"), ("서울", "서울시")]) == [3, 1]
assert natural_labels(["file12", "file2", "file01"]) == ["file01", "file2", "file12"]
```

## Version 0.2 measurements

In two local runs the worker packed 160 rectangles **46–79×** faster than rectpack and counted triangles from 35,000 edges **7.9–9.1×** faster than NetworkX including graph construction. The Python references won for small calls. The 100,000-item consecutive grouping test also favored more-itertools. For strict calendar dates the built-in `date.fromisoformat` was fastest. See [all measurements](BENCHMARKS.md) for workloads, other libraries and individual timings.

## What version 0.2 adds

| Python function | Reference | Supported input |
| --- | --- | --- |
| `triangle_counts` | [NetworkX triangles](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.cluster.triangles.html) | Undirected graph of up to 65,536 nodes numbered from zero, with up to a million input edges. Ignores loops and merges duplicate edges. Returns a count per node. |
| `coordinates_to_tuples` | [openpyxl coordinate_to_tuple](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.utils.cell.html) | List of unpadded A1 addresses up to XFD1048576. Letter case is ignored. Outputs **one-based** row and column. |
| `cells_to_addresses` | [XlsxWriter xl_rowcol_to_cell](https://xlsxwriter.readthedocs.io/utility.html) | Up to a million **zero-based** row and column pairs. Outputs relative A1 addresses. |
| `parse_dates` | [isodate parse_date](https://pypi.org/project/isodate/) and [python-dateutil isoparser.parse_isodate](https://pypi.org/project/python-dateutil/) | Strict Gregorian `YYYY-MM-DD`, years 0001–9999, returned as Python date objects. |
| `consecutive_groups` | [more-itertools consecutive_groups](https://more-itertools.readthedocs.io/en/stable/api.html) | A list or tuple of up to a million integers in [−10⁹, 10⁹]. Materializes ascending runs in input order. Duplicates break a run. |
| `pack_rectangles` | [rectpack MaxRectsBssf](https://pypi.org/project/rectpack/) | Ordered, single-bin, best short side fit with optional rotation. Up to 4,096 rectangles, integer dimensions 1–32,767. Each result is `(x, y, width, height)` or `None`. |
| `extract_cycles` | [rainflow extract_cycles](https://pypi.org/project/rainflow/) | Up to a million integers in [−10⁹, 10⁹]. Returns range, mean, count and original start and end indices. |
| `frechet_tracks_batch` | Discrete Fréchet recurrence, compared with Python and [Shapely](https://shapely.readthedocs.io/en/stable/reference/shapely.frechet_distance.html) | Pairs of 2D paths with 2–4,096 points each. Different lengths and floating-point positions are allowed. Coordinate magnitudes must be at most 10⁹. Use ordinary pixel-scale values. |

The floating-point path function uses squared distances in binary64, which can underflow for extremely small separations. On 96 irregular pairs the worker and an independent reachability test agreed. Shapely 2.2.0 with GEOS 3.14.1 gave different distances for eight. See the [reproducible comparison](benchmarks/results/track-differences.json).

## Original operations

| Function | Reference behavior | Example use |
| --- | --- | --- |
| `rouge_l_batch` | [rouge-score 0.1.2](https://pypi.org/project/rouge-score/0.1.2/) `RougeScorer(["rougeL"], use_stemmer=False)` | Score a batch of summaries |
| `lcsseq_batch` | [textdistance 4.6.3](https://pypi.org/project/textdistance/4.6.3/) `lcsseq(a,b)` for two strings with default settings | Recover the exact Unicode subsequence, including tie choices |
| `lcs_length_batch` | `textdistance.lcsseq.similarity(a,b)` | Get lengths using one row of counters |
| `frechet_batch` | [frechetdist 0.6](https://pypi.org/project/frechetdist/0.6/) `frdist` on equal-length 2D integer paths | Compare object tracks with different timing |

## Use a local wheel

Use Python 3.10 or later on the supported Linux architecture. The tests used Python 3.12.16. Run from outside the source checkout so Python imports the installed package.

```bash
python -m pip install ./rattle_seqmetrics-0.3.0-py3-none-linux_x86_64.whl
```

```python
from datetime import date
from rattle_seqmetrics import (
    cells_to_addresses, consecutive_groups, coordinates_to_tuples,
    extract_cycles, frechet_batch, frechet_tracks_batch, lcs_length_batch,
    lcsseq_batch, pack_rectangles, parse_dates, rouge_l_batch, triangle_counts,
)

assert cells_to_addresses([(0, 0), (8, 26)]) == ["A1", "AA9"]
assert coordinates_to_tuples(["A1", "AA9"]) == [(1, 1), (9, 27)]
assert parse_dates(["2024-02-29"]) == [date(2024, 2, 29)]
assert consecutive_groups([2, 3, 3, 4, 8]) == [[2, 3], [3, 4], [8]]
assert triangle_counts(4, [(0, 1), (1, 2), (2, 0)]) == {0: 1, 1: 1, 2: 1, 3: 0}
assert pack_rectangles(8, 8, [(8, 8), (1, 1)]) == [(0, 0, 8, 8), None]
assert extract_cycles([0, 4]) == [(4, 2.0, 0.5, 0, 1)]

pairs = [("ab", "ba"), ("ba", "ab"), ("서울역", "서울시")]
assert lcsseq_batch(pairs) == ["a", "b", "서울"]
assert lcs_length_batch(pairs) == [1, 1, 2]
ko = rouge_l_batch([("서울 출발", "서울 도착")], tokenizer=str.split)
assert ko[0].fmeasure == 0.5

a = [(0, 0), (3, 4), (3, 4)]
b = [(0, 0), (0, 0), (3, 4)]
assert frechet_batch([(a, b)]) == [0.0]
assert frechet_tracks_batch([(a, [(0.0, 0.0), (3.0, 4.5)])]) == [0.5]
```

## Build from source

Install the [pinned unofficial rattleup distribution](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496). The compiler and its cached standard library must come from the same release. A local copy can be set up with these commands on Linux. This download is about 925 MB and requires `zstd` for extraction.

```bash
mkdir -p "$HOME/.local/opt/rattle-3237c1496"
tool="$HOME/.local/opt/rattle-3237c1496"
curl -fL https://github.com/mikamika06/rattleup/releases/download/rattle-3237c1496/rattle-x86_64-linux.tar.zst -o "$tool/tool.tar.zst"
echo "71fce15c5c67b74e81a5236d9e5d1a3018adb6ad7244cd82bafa6cd810b3d78f  $tool/tool.tar.zst" | sha256sum -c -
tar --zstd -xf "$tool/tool.tar.zst" -C "$tool"
export PATH="$tool/rattle-x86_64-linux/bin:$PATH"
```

From the project root, use a clean environment and build the worker with proof checking enabled.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install build -r requirements-test.txt
make engine
make test
make negative
make wheel
python -m benchmarks.expanded --repeats 12
python -m benchmarks.run --extended --repeats 12
python -m benchmarks.check_tracks
```

`make engine` places the executable and required notices under `rattle_seqmetrics/`. The wheel bundles these files. The Git source tree excludes generated binaries. If you choose a separate executable, set `RATTLE_SEQMETRICS_BIN` to an absolute path you trust.

## Reproduce the three-way comparison

Run after `make engine` and dependency installation above. The measured Rust build used rustc 1.90.0 at optimization level 3 with AVX2 enabled. [The generator](scripts/rust_control.py) writes copies to `build/rust-control`, removing only dialect markers, totality attributes and single-line postconditions. Rust uses the system dynamic loader and Rattle is a static PIE. These startup differences matter for short jobs.

```bash
python scripts/rust_control.py
RATTLE_SEQMETRICS_BIN="$PWD/build/rust-control/worker" python -m pytest -q tests
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m benchmarks.compare > my-run.json
python -m benchmarks.compare --markdown my-run.json > my-run.md
python survey/expand.py --output my-screen.csv
```

The benchmark checks every output against the primary Python reference. Integer and structured outputs must match exactly. Distances and BM25 scores use a relative tolerance of 1e-12 and an absolute tolerance of 1e-12, relaxed to 1e-9 km for spherical distances. After one warm-up, each six-call block uses all permutations of the three backends and the second block reverses their order. Extra controls run after the three primary methods. The large input is the primary decision case. For a practical pass, both blocks must show at least 2× speedup and 10 ms saved per call on their respective medians. Repeated timing on shared hardware cannot establish a universal language ranking.

## Limits and performance

- One process per nonempty batch. Text scoring uses four bytes per code point or token. Integer path coordinates use four bytes and floating-point ones use eight. Each record adds a 12-byte header. Requests are capped at 16 MiB with a 120-second subprocess timeout. Split long jobs into smaller batches.
- Each string accepts up to 4096 Python code points for LCS or 4096 tokens for ROUGE-L. Pairs can have different lengths. The default tokenization keeps lowercase ASCII words and digits after lowercasing. **Korean-only inputs score zero with the default**, as in the reference. Pass `tokenizer=str.split` for whitespace tokens. Stemming and sentence-level `rougeLsum` are outside this API.
- In `frechet_batch`, each curve must have 2–4096 points. Both curves must have the same point count. Use Python integer pairs in [−20000, 20000]. Floating coordinates and higher dimensions are unsupported. A common translation and squared distances allow exact integer comparisons, followed by a single Python square root.
- For LCS and Fréchet, time is quadratic for equal-length inputs. The score and distance functions use linear working space for a pair. Subsequence reconstruction adds one byte per input cell for traceback. The process also buffers the request and response.
- For small one-off requests process startup dominates. On batches, compare the results with existing native options such as RapidFuzz and Shapely before choosing. [Benchmark samples and method](BENCHMARKS.md) cover both regimes.
- Research preview for local experiments with trusted data. The checked build includes 37 postconditions on 11 local functions. Python and end-to-end behavior are tested separately.

## Prior work and attribution

The code implements standard dynamic programming recurrences independently. Upstream packages serve as test references and are separate installations. This repository has no affiliation with their authors or Anthropic.

A public GitHub search on 2026-12-30 combined `"anthropics/rattle"` with phrases including `"textdistance"`, `"LCSSeq"`, `"rouge-score"`, `"rougeL"`, `"frechetdist"` `"Fréchet"`, `"networkx"`, `"rectpack"`, `"rainflow"`, `"openpyxl"`, `"more-itertools"`, `"isodate"` and `"xlsxwriter"` in repository names, descriptions and READMEs. No exact package ports surfaced in that search. There is related work, including [Rattle LeetCode's byte LCS](https://github.com/PeaBrane/rattle-leetcode/blob/main/src/lcs.rt) and [similar-rattle](https://github.com/jiayaoqijia/similar-rattle). Unindexed and private sources are outside that search.

Related Rattle projects include [qrcode-rattle](https://github.com/jiayaoqijia/qrcode-rattle), [semver-rattle](https://github.com/jiayaoqijia/semver-rattle) and [rattle-toposort](https://github.com/telotonet/rattle-toposort). This project targets the Python batch APIs above, including precomputed matrix penalties and dependency layers. Searches of public project names, descriptions and READMEs cannot establish novelty.

Original project code is under the [MIT license](LICENSE). Compiled packages include the Rattle standard library and separate notices. See [the upstream research preview](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
