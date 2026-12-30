# Proof scope and validation

The 18 source modules are compiled with the [Rattle research preview](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md). The checked build uses `rattle-run --name metrics --proved --release --threads 4 --build-only` on `engine/`. The wrapper runs the bodies, theorem and verdict stages. There are no extra axiom flags. The build requires the unofficial rattleup distribution listed in the README.

## Local functional contracts

The functions below use `#[total]` and 37 postconditions. The AnTT default tactic is imported in `engine/proofs/Lib.antt`. The solver checks the following statements for arbitrary arguments of their respective types.

| Function | Postconditions |
| --- | --- |
| [cell::value](engine/src/cell.rt) | A match increments the diagonal counter with saturation at the maximum u32. A mismatch takes the greater of up and left. |
| [cell::direction](engine/src/cell.rt) | If the current score equals the score above, return up. Otherwise prefer left when equal and take diagonal in the remaining case. |
| [bottleneck::step](engine/src/bottleneck.rt) | A cell costs the maximum of its local squared separation and the minimum cost among three predecessors. The six implications cover all possible minima and ties. |
| [fit::improves](engine/src/fit.rt) | A feasible placement strictly improves the current score if either leftover side is smaller than that score. Ties preserve the previous choice. |
| [reversal::turn](engine/src/reversal.rt) | Strict peaks and troughs qualify as turns. Weakly monotone sequences do not. |
| [reversal::closes](engine/src/reversal.rt) | An excursion closes if the newer amplitude equals or exceeds the older one. |
| [adjacency::consecutive](engine/src/groups.rt) | Adjacent nonnegative words are consecutive exactly when the latter is the successor of the former. The maximum word has no successor. |
| [costs::edit](engine/src/scores.rt) | The result is the minimum of the insertion, deletion and diagonal costs, including ties. |
| [costs::run_increment](engine/src/scores.rt) | A QR run contributes zero below length five, three at five and one per additional cell. |
| [next_layer::advance](engine/src/search.rt) | The new job depth is the maximum of its old depth and its parent's depth plus one, with saturation at the maximum word. |
| [digits::doubled](engine/src/batch.rt) | The doubled Luhn digit is twice its value for 0–4, twice its value less nine for 5–9, or zero outside the decimal domain. |

These formulas specify individual decisions. In particular, the direction contract does not itself establish that a diagonal move picks matching characters. That property depends on the recurrence and the surrounding iteration.

## Tests and limits

- `make negative` changes the up direction from 0 to 1 in a temporary copy. The checked build failed with an unproved `cell-direction` goal as expected. The script checks for this diagnostic and fails on unrelated compile errors.
- `make test` passed 217 tests on each worker. The binary alphabet test covers all 3,969 ordered pairs of strings of length zero through five, enumerates their possible subsequences independently, and compares the selected string to textdistance. Further cases include 254 Unicode or tie pairs and 504 default ROUGE-L inputs. Three additional examples use a whitespace tokenizer.
- 84 small paths were checked against both frechetdist and an independent threshold reachability search. The suite checks extreme coordinates, repeated points, reversal, unequal lengths, a 4,096-point path and malformed records.
- Packing is compared against sequential rectpack layouts and checked for bin containment and nonoverlap. Rainflow uses randomized histories, plateaus and a total-variation check. Grouping covers disordered inputs, repeats and the maximum item limit.
- Tests cover all 16,384 Excel columns, conversion back to the input coordinates after adjusting the index base, century leap years and invalid dates. Graph tests include cliques, isolated vertices, loops, duplicate edges, randomly generated graphs and the maximum node count.
- On 96 forward-moving synthetic trajectory pairs, the binary64 extension agreed with Shapely. On 96 irregular pairs, it matched a separate threshold reachability algorithm and a Python DP reference. Shapely 2.2.0 / GEOS 3.14.1 produced a different value for eight of those irregular pairs. These cases remain in the tests and [diagnostic output](benchmarks/results/track-differences.json).
- The iteration, input/output handling and traceback modules use the supported Rust dialect within Rattle. They participate in the checked build but do not specify or prove an end-to-end optimality theorem. The Python wrapper, tokenizer, external packages and floating-point scores are outside the formal contracts. Differential tests are finite. The compiler, formal model, hardware and toolchain have their own trust assumptions.

The added tests cover edit distance over Unicode, QR masks, dependency waves and cycles, BM25 scores with repeated or unknown terms, stable sort keys, antimeridian and polar distances, and all allowed decimal string lengths. The Rust benchmark build drops the proof annotations. It has no checked Rattle verdict.

## Local build evidence

This worker was built on Linux with a successful verdict in release mode. The digest is provided for comparison and may depend on the build environment.

| Component | Value |
| --- | --- |
| Upstream commit | `3237c1496bb7566637d2bacf51c67d8c984d4e56` |
| Compiler SHA-256 | `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` |
| Worker SHA-256 | `78dc73782544c8ed4c5a7fbfebe55b97ae567e17409459c9d2286d571f4f74cb` |
| Build entry point | [scripts/build.sh](scripts/build.sh) |
| Rejection check | [scripts/negative.sh](scripts/negative.sh) |
