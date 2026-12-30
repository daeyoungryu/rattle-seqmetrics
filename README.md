# rattle-seqmetrics

A Python interface to a local, compiled [Rattle](https://github.com/anthropics/rattle) worker for batch calculations. The runtime uses only the standard library and one worker process per nonempty call. The worker targets **Linux x86-64 with AVX2**. This is an experimental project for trusted local data.

Start with the [timings](BENCHMARKS.md), [proof scope](PROOFS.md) and [300-package screen](survey/README.md). The screen selected five tasks. We also compared the date task with python-dateutil, an additional candidate from the review list. Project downloads refer to the upstream packages, and do not measure adoption of this project.

## Where it helped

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
python -m pip install ./rattle_seqmetrics-0.2.0-py3-none-linux_x86_64.whl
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

## Limits and performance

- One process per nonempty batch. Text scoring uses four bytes per code point or token. Integer path coordinates use four bytes and floating-point ones use eight. Each record adds a 12-byte header. Requests are capped at 16 MiB with a 120-second subprocess timeout. Split long jobs into smaller batches.
- Each string accepts up to 4096 Python code points for LCS or 4096 tokens for ROUGE-L. Pairs can have different lengths. The default tokenization keeps lowercase ASCII words and digits after lowercasing. **Korean-only inputs score zero with the default**, as in the reference. Pass `tokenizer=str.split` for whitespace tokens. Stemming and sentence-level `rougeLsum` are outside this API.
- In `frechet_batch`, each curve must have 2–4096 points. Both curves must have the same point count. Use Python integer pairs in [−20000, 20000]. Floating coordinates and higher dimensions are unsupported. A common translation and squared distances allow exact integer comparisons, followed by a single Python square root.
- For LCS and Fréchet, time is quadratic for equal-length inputs. The score and distance functions use linear working space for a pair. Subsequence reconstruction adds one byte per input cell for traceback. The process also buffers the request and response.
- For small one-off requests process startup dominates. On batches, compare the results with existing native options such as RapidFuzz and Shapely before choosing. [Benchmark samples and method](BENCHMARKS.md) cover both regimes.
- Research preview for local experiments with trusted data. The checked build includes 25 postconditions on seven local functions. Python and end-to-end behavior are tested separately.

## Prior work and attribution

The code implements standard dynamic programming recurrences independently. Upstream packages serve as test references and are separate installations. This repository has no affiliation with their authors or Anthropic.

A public GitHub search on 2026-12-30 combined `"anthropics/rattle"` with phrases including `"textdistance"`, `"LCSSeq"`, `"rouge-score"`, `"rougeL"`, `"frechetdist"` `"Fréchet"`, `"networkx"`, `"rectpack"`, `"rainflow"`, `"openpyxl"`, `"more-itertools"`, `"isodate"` and `"xlsxwriter"` in repository names, descriptions and READMEs. No exact package ports surfaced in that search. There is related work, including [Rattle LeetCode's byte LCS](https://github.com/PeaBrane/rattle-leetcode/blob/main/src/lcs.rt) and [similar-rattle](https://github.com/jiayaoqijia/similar-rattle). Unindexed and private sources are outside that search.

Original project code is under the [MIT license](LICENSE). Compiled packages include the Rattle standard library and separate notices. See [the upstream research preview](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
