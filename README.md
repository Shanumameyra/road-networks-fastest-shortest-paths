# 32 Road Networks: Fastest Python Shortest Paths

[![make.fun bounty](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/Shanumameyra/road-networks-fastest-shortest-paths/rank.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/Shanumameyra/road-networks-fastest-shortest-paths/reward.svg)](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

Entry for the make.fun bounty
[32 Road Networks: Fastest Python Shortest Paths](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5):
for each of up to 32 directed road maps, report how many nodes are
reachable from the dispatch hubs and the sum of their shortest
distances, as fast as possible in Python 3.13 (standard library only).

## Approach

- **Parsing** — the input is decimal integers separated by single spaces
  and LFs. Translating separators to commas turns it into a JSON array,
  which CPython's C scanner (`_json.make_scanner`, the engine behind
  `json.loads` without compiling the `json` package) reads about twice
  as fast as `map(int, data.split())`; a `map(int, ...)` fallback covers
  any environment without the scanner.
- **Graph** — adjacency lists of packed integers (`weight << 13 |
  target`; node ids are below 8192), so relaxing a road needs no tuple
  unpacking. Dense maps (at least 20 roads per node, mostly parallel
  roads) instead keep parallel target/weight lists, which measured
  faster there.
- **Shortest paths** — multi-source Dijkstra from all hubs at once, heap
  entries packed as `distance << 13 | node` in the C heap (`_heapq`),
  stale entries skipped, reachable count and distance sum accumulated
  as nodes settle. Distances are exact Python integers (sums can pass
  10^13).
- **Small weights** — when a sampled, then confirmed, maximum road
  length is at most 10, Dial's bucket Dijkstra with a circular array of
  `max_weight + 1` buckets replaces the heap; this wins on
  zero-length-road maps.

## Verification

- Matches all three public examples (`ex1-brief`, `ex2-edges`,
  `p1-practice`) byte for byte.
- Fuzz-checked against a naive Bellman-Ford reference on 301 generated
  cases (edge cases, zero/small/large weights, dense parallel roads).
- Local timing (Python 3.12, shared CPU, startup included): practice
  test ~98 ms; generated hidden-shaped tests (30k–80k roads: largest
  map, chains, grids, dense, zero-length, 32 sparse maps) 83–136 ms,
  against the 750 ms cap.

## Run

The grader runs `python3 -P -s main.py`; the program reads the single
file in `$MAKEFUN_INPUT_DIR` (default `/input`) and writes the matching
`.out` file to `$MAKEFUN_OUTPUT_DIR` (default `/output`), one
`reachable sum` line per map.

## License

MIT — see [LICENSE](LICENSE).
