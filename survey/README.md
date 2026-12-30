# Selecting Rattle experiments from 300 PyPI projects

The [ranked CSV](top300.csv) covers the 300 most downloaded projects in a November 2026 PyPI snapshot. Three tasks stand out for a first batch test. Each has a compact input, a repeatable calculation and a Python reference with a well-defined result.

| Rank | Project | November downloads | First experiment | What could affect the result |
| ---: | --- | ---: | --- | --- |
| 122 | [NetworkX](https://networkx.org/documentation/stable/_modules/networkx/algorithms/cluster.html#triangles) | 294,195,813 | Count triangles on simple undirected graphs with integer vertex IDs. | Triangle density, graph construction and the cost of moving edges to the worker. |
| 174 | [isodate](https://raw.githubusercontent.com/gweis/isodate/master/src/isodate/isodates.py) | 201,049,159 | Parse strict `YYYY-MM-DD` calendar dates. | Reconstructing Python date objects and competing with `datetime.date.fromisoformat` on this subset. |
| 182 | [XlsxWriter](https://xlsxwriter.readthedocs.io/utility.html) | 187,066,437 | Convert zero-based row and column indices to relative A1 cell addresses. | Short strings, repeated column names and the cost of returning every cell address. |

NetworkX exposes triangle counts per vertex. For a graph-wide total, sum those counts and divide by three. Check isolated vertices, disconnected graphs and cliques. For dates, check century leap-year rules and reject malformed input separately, since the upstream parser accepts additional ISO forms. For cells, test both sides of the Z/AA and ZZ/AAA boundaries. Absolute addresses and worksheet names are outside this comparison.

Two further tasks are worth timing if the application has enough work per call. [openpyxl](https://openpyxl.readthedocs.io/en/stable/_modules/openpyxl/utils/cell.html) at rank 101 performs the reverse cell conversion with **one-based** results. [more-itertools](https://more-itertools.readthedocs.io/en/stable/_modules/more_itertools/more.html) at rank 134 groups consecutive integers in input order. A fair comparison must consume the lazy groups and preserve duplicate values and descending breaks.

## Follow-up

The [worker benchmarks](../BENCHMARKS.md) now cover the five selected tasks. A sixth reference, python-dateutil, was added for the strict Gregorian date subset. The CSV retains the original screening decisions so the selection process can be reproduced.

## How the screen works

The project names, order and counts come directly from the snapshot. Decisions are manual engineering judgments about suitability for a separate Rattle worker. A high package rank says little about how often a particular function runs. Downloads can include repeated installations, CI and transitive dependencies.

| CSV decision | Projects | Meaning |
| --- | ---: | --- |
| `benchmark` | 5 | A bounded batch operation has a clear reference. The three initial choices and two alternatives appear above. |
| `review` | 8 | A concrete operation needs more work on semantics, state or the cost of conversion. |
| `defer` | 258 | A broad category suggests profiling first. Common reasons include I/O, compiled backends, Python object state and complex grammars. |
| `exclude` | 29 | Outside the scope of this numerical and text performance study. |

The 13 individually considered tasks link to upstream documentation or source in the CSV. The remaining rows link to project pages for identification and use shared category rationales. For instance, SQLAlchemy and joblib need a specific workload to separate Python processing from database access or worker scheduling. These labels do not establish a performance bottleneck. The screen does not check every release or establish whether a Rattle implementation already exists.

Measure identical outputs on the same input, from small calls to large batches. Report startup, serialization and conversion back into Python values in the end-to-end comparison. If a prepared data structure changes the timing, report that case separately. A limited input domain supports a claim about that operation only. This survey contains no measured speedup or proof of correctness.

## Data and reproduction

On 2026-12-30 KST, the [published data](https://hugovk.github.io/top-pypi-packages/top-pypi-packages-30-days.min.json) and the [pinned JSON](https://raw.githubusercontent.com/hugovk/top-pypi-packages/59933253cae12571f75535600e0cbfe39f02562b/top-pypi-packages-30-days.min.json) were both retrieved successfully and matched byte for byte. The snapshot records an update at 2026-12-01 06:58:41 UTC. Despite the filename, the [upstream query](https://github.com/hugovk/top-pypi-packages/blob/59933253cae12571f75535600e0cbfe39f02562b/clickhouse.py) selects the preceding calendar month from the [ClickHouse PyPI dataset](https://clickpy.clickhouse.com/). It sorts by downloads descending and breaks ties by project name. The CSV uses the first 300 of 15,000 records with no exclusions before ranking.

For context, RapidFuzz ranks 242 in the same snapshot. Shapely ranks 366, rouge-score 1,897 and textdistance 2,744. The snapshot contains no entry named frechetdist. Its absence gives no exact rank or download count.

Run from the repository root with Python 3.10 or newer. The generator uses the standard library and checks the pinned SHA-256 digest and exact project membership. A changed snapshot requires a new classification review.

```sh
# Verify the checked-in CSV against the pinned upstream data.
python survey/generate.py --check

# Rebuild the CSV from the same pinned data.
python survey/generate.py

# Verify offline using a local copy of the pinned JSON.
python survey/generate.py --snapshot /path/to/top-pypi-packages-30-days.min.json --check
```

Snapshot SHA-256 is `d502e930718526669932733ad284d921e2bcd6b315148c810382a9d20113c9e0`. The live download URL rolls forward each month. Use the pinned link for reproduction.
