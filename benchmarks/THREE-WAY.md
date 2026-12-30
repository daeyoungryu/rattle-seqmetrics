# Python, Rust and checked Rattle on the same batches

Each number is the median elapsed time in milliseconds across 12 calls, including input conversion, worker startup, transfer and output conversion. The times exclude setup of inputs and indexes. The two workers use the same algorithms, transport and Python adapters. The Rust build removes the Rattle annotations and compiles the executable statements with rustc. The Python column measures the named API with its normal dependencies, which may use native code.

A pass requires both a 2× speedup and 10 ms saved against the primary reference on the medians of **each** block of six calls. Every timed result was checked. The rule measures practical gains on these inputs. It is not a statistical significance test.

For each task, large is the main batch selected before timing. Rust / Rattle above one means the Rattle worker was faster. [Samples and versions](results/three-way.json) · [Inputs and checks](compare.py) · [Scope and reproduction](../README.md)

## Main batches

| Operation | Reference | Workload | Python ms | Rust ms | Rattle ms | Python / Rust | Python / Rattle | Rust / Rattle | Pass |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| rouge_l_batch | rouge-score | 24 x 128 tokens per side | 119.356 | 10.239 | 8.198 | 11.66 | 14.56 | 1.249 | Rust, Rattle |
| lcsseq_batch | textdistance | 24 x 128 characters per side | 508.395 | 8.986 | 3.787 | 56.58 | 134.25 | 2.373 | Rust, Rattle |
| lcs_length_batch | textdistance | 24 x 128 characters per side | 377.001 | 3.664 | 3.322 | 102.89 | 113.50 | 1.103 | Rust, Rattle |
| frechet_batch | frechetdist | 24 x 128 points per side | 2023.983 | 7.810 | 5.065 | 259.16 | 399.63 | 1.542 | Rust, Rattle |
| pack_rectangles | rectpack | 160 items | 132.582 | 5.216 | 2.846 | 25.42 | 46.58 | 1.833 | Rust, Rattle |
| extract_cycles | rainflow | 100,000 items | 62.778 | 41.158 | 39.775 | 1.53 | 1.58 | 1.035 | — |
| consecutive_groups | more-itertools | 100,000 items | 36.140 | 38.163 | 31.277 | 0.95 | 1.16 | 1.220 | — |
| coordinates_to_tuples | openpyxl | 100,000 items | 99.930 | 52.128 | 38.934 | 1.92 | 2.57 | 1.339 | Rust, Rattle |
| cells_to_addresses | xlsxwriter | 100,000 items | 154.841 | 47.931 | 41.029 | 3.23 | 3.77 | 1.168 | Rust, Rattle |
| parse_dates | isodate | 50,000 items | 126.174 | 28.522 | 24.097 | 4.42 | 5.24 | 1.184 | Rust, Rattle |
| triangle_counts | networkx-from-edges | 1,200 nodes, 35,000 edges | 176.024 | 24.116 | 22.203 | 7.30 | 7.93 | 1.086 | Rust, Rattle |
| frechet_tracks_batch | python-dp | 24 pairs of 128 and 96 points | 113.980 | 8.098 | 2.944 | 14.08 | 38.71 | 2.750 | Rust, Rattle |
| edit_distance_batch | nltk | 16 pairs of 128 characters | 151.982 | 3.761 | 1.665 | 40.41 | 91.30 | 2.259 | Rust, Rattle |
| qr_penalties_batch | qrcode | 32 matrices of 97 x 97 | 94.462 | 17.153 | 16.533 | 5.51 | 5.71 | 1.037 | Rust, Rattle |
| dependency_layers | toposort | 2,560 jobs, 80 waves | 79.857 | 5.939 | 3.528 | 13.45 | 22.64 | 1.684 | Rust, Rattle |
| BM25Index.scores | rank-bm25 | 4,096 documents, 24 queries | 135.454 | 11.470 | 8.160 | 11.81 | 16.60 | 1.406 | Rust, Rattle |
| natural_labels | natsort | 50,000 labels | 306.747 | 32.707 | 25.835 | 9.38 | 11.87 | 1.266 | Rust, Rattle |
| sort_releases | semver | 10,000 X.Y.Z strings | 298.716 | 5.849 | 4.402 | 51.07 | 67.87 | 1.329 | Rust, Rattle |
| great_circle_km | geopy | 16,000 location pairs | 169.397 | 25.765 | 27.590 | 6.57 | 6.14 | 0.934 | Rust, Rattle |
| valid_check_digits | python-stdnum | 50,000 synthetic codes | 185.622 | 9.735 | 8.631 | 19.07 | 21.51 | 1.128 | Rust, Rattle |

## Small calls

| Operation | Reference | Workload | Python ms | Rust ms | Rattle ms | Python / Rust | Python / Rattle | Rust / Rattle | Pass |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| rouge_l_batch | rouge-score | 1 x 16 tokens per side | 0.077 | 3.313 | 3.293 | 0.02 | 0.02 | 1.006 | — |
| lcsseq_batch | textdistance | 1 x 16 characters per side | 0.169 | 2.643 | 0.818 | 0.06 | 0.21 | 3.233 | — |
| lcs_length_batch | textdistance | 1 x 16 characters per side | 0.175 | 2.336 | 1.023 | 0.07 | 0.17 | 2.283 | — |
| frechet_batch | frechetdist | 1 x 16 points per side | 0.727 | 2.351 | 1.101 | 0.31 | 0.66 | 2.136 | — |
| pack_rectangles | rectpack | 8 items | 0.137 | 3.479 | 1.228 | 0.04 | 0.11 | 2.833 | — |
| extract_cycles | rainflow | 128 items | 0.069 | 2.419 | 2.234 | 0.03 | 0.03 | 1.083 | — |
| consecutive_groups | more-itertools | 128 items | 0.029 | 2.929 | 1.957 | 0.01 | 0.01 | 1.496 | — |
| coordinates_to_tuples | openpyxl | 128 items | 0.069 | 1.932 | 1.026 | 0.04 | 0.07 | 1.884 | — |
| cells_to_addresses | xlsxwriter | 128 items | 0.094 | 2.107 | 0.778 | 0.04 | 0.12 | 2.707 | — |
| parse_dates | isodate | 128 items | 0.189 | 4.303 | 0.972 | 0.04 | 0.19 | 4.425 | — |
| triangle_counts | networkx-from-edges | 20 nodes, 32 edges | 0.083 | 3.553 | 0.718 | 0.02 | 0.12 | 4.947 | — |
| frechet_tracks_batch | python-dp | 1 pairs of 16 and 12 points | 0.060 | 1.682 | 0.867 | 0.04 | 0.07 | 1.941 | — |
| edit_distance_batch | nltk | 1 pair of 16 characters | 0.129 | 1.802 | 0.794 | 0.07 | 0.16 | 2.271 | — |
| qr_penalties_batch | qrcode | 1 matrix of 21 x 21 | 0.103 | 1.744 | 0.905 | 0.06 | 0.11 | 1.926 | — |
| dependency_layers | toposort | 8 jobs, 4 waves | 0.021 | 2.090 | 0.822 | 0.01 | 0.03 | 2.544 | — |
| BM25Index.scores | rank-bm25 | 16 documents, 1 query | 0.100 | 1.720 | 0.967 | 0.06 | 0.10 | 1.778 | — |
| natural_labels | natsort | 50 labels | 0.200 | 1.800 | 0.815 | 0.11 | 0.25 | 2.209 | — |
| sort_releases | semver | 10 X.Y.Z strings | 0.111 | 2.077 | 0.975 | 0.05 | 0.11 | 2.129 | — |
| great_circle_km | geopy | 16 location pairs | 0.108 | 1.789 | 1.286 | 0.06 | 0.08 | 1.391 | — |
| valid_check_digits | python-stdnum | 50 synthetic codes | 0.140 | 2.109 | 1.168 | 0.07 | 0.12 | 1.806 | — |

## Additional text and path cases

| Operation | Reference | Workload | Python ms | Rust ms | Rattle ms | Python / Rust | Python / Rattle | Rust / Rattle | Pass |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| rouge_l_batch | rouge-score | 1 x 128 tokens per side | 6.636 | 6.619 | 3.495 | 1.00 | 1.90 | 1.894 | — |
| rouge_l_batch | rouge-score | 8 x 256 tokens per side | 94.130 | 3.597 | 3.748 | 26.17 | 25.12 | 0.960 | Rust, Rattle |
| lcsseq_batch | textdistance | 1 x 128 characters per side | 14.378 | 4.243 | 0.989 | 3.39 | 14.54 | 4.291 | Rattle |
| lcsseq_batch | textdistance | 8 x 256 characters per side | 397.679 | 7.120 | 2.956 | 55.85 | 134.54 | 2.409 | Rust, Rattle |
| lcs_length_batch | textdistance | 1 x 128 characters per side | 14.447 | 3.058 | 0.867 | 4.72 | 16.66 | 3.526 | Rattle |
| lcs_length_batch | textdistance | 8 x 256 characters per side | 509.091 | 4.682 | 4.416 | 108.73 | 115.27 | 1.060 | Rust, Rattle |
| frechet_batch | frechetdist | 1 x 128 points per side | 80.026 | 2.956 | 1.174 | 27.08 | 68.16 | 2.517 | Rust, Rattle |

## Other controls on the main batches

| Operation | Alternative | Alternative ms | Rust ms | Rattle ms | Alternative / Rattle |
|---|---|---:|---:|---:|---:|
| rouge_l_batch | rapidfuzz | 2.475 | 10.239 | 8.198 | 0.30 |
| lcs_length_batch | rapidfuzz | 0.067 | 3.664 | 3.322 | 0.02 |
| frechet_batch | shapely | 7.459 | 7.810 | 5.065 | 1.47 |
| parse_dates | python-dateutil | 155.330 | 28.522 | 24.097 | 6.45 |
| parse_dates | date.fromisoformat | 7.902 | 28.522 | 24.097 | 0.33 |
| triangle_counts | networkx-prebuilt | 111.408 | 24.116 | 22.203 | 5.02 |
| frechet_tracks_batch | shapely | 4.777 | 8.098 | 2.944 | 1.62 |
| edit_distance_batch | rapidfuzz | 0.075 | 3.761 | 1.665 | 0.05 |
| sort_releases | tuple-key | 13.854 | 5.849 | 4.402 | 3.15 |

RapidFuzz and Shapely use native algorithms. The tuple key handles only the valid numeric version triples in this workload. The prebuilt NetworkX control excludes constructing the graph. Strict ISO dates admit a specialized standard library implementation. The two Fréchet comparisons use different coordinate types and references. See the [known Shapely discrepancies](../PROOFS.md) on additional irregular tracks.
