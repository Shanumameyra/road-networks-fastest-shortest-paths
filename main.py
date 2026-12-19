# SPDX-License-Identifier: MIT
"""Fastest multi-source shortest paths for up to 32 road maps.

Strategy, tuned against generated maps shaped like the brief's families
(grids, chains with shortcuts, dense parallel roads, zero-length roads,
sparse maps, the largest 5000-node / 25000-road map):

* Parse: the input is plain decimal integers separated by one space or LF.
  Translating the separators to commas turns it into a JSON array, which
  CPython's C scanner (_json.make_scanner, the engine behind json.loads
  without importing/compiling the json package) reads roughly twice as
  fast as map(int, data.split()).  A trailing "0" absorbs the final
  separator; the extra integer is never read because maps are consumed
  by count.  Falls back to map(int, ...) if the scanner is unavailable.
* Graph: adjacency lists of packed integers (weight << 13 | target);
  node ids are < 5000 < 8192, so one int carries a whole road and the
  relax loop needs no tuple unpacking.
* Dense maps (roads >= 20 * nodes, i.e. mostly parallel roads) keep two
  parallel lists (targets, weights) instead: building them reuses the
  parsed int objects and relaxing zips them, which measured faster
  there than packing.
* Shortest paths: Dijkstra from all hubs at once, heap entries packed
  as (distance << 13 | node) in the C heap (_heapq, avoiding heapq.py
  compile time), stale entries skipped by comparing with dist[].
  Reachable count and distance sum accumulate as nodes settle, so no
  final scan is needed.  Distances stay exact Python ints.
* Small integer weights (detected by sampling, confirmed by a C max):
  Dial's bucket Dijkstra with a circular array of max_weight + 1
  buckets -- queued distances always lie within [cur, cur + max_weight]
  -- which beats the heap on zero-length / small-weight maps.
"""
import os
from _heapq import heappop, heappush

INF = 1 << 62
_SEP = bytes.maketrans(b" \n", b",,")


def _parse(data):
    try:
        from _json import make_scanner

        class _Ctx:
            pass

        ctx = _Ctx()
        ctx.object_hook = None
        ctx.object_pairs_hook = None
        ctx.parse_float = float
        ctx.parse_int = int
        ctx.parse_constant = float
        ctx.strict = True
        ctx.memo = {}
        scan = make_scanner(ctx)
        text = data.translate(_SEP).decode()
        if text and text[-1] != ",":
            text += ","
        return scan("[" + text + "0]", 0)[0]
    except Exception:
        return list(map(int, data.split()))


def solve(data):
    a = _parse(data)
    p = 1
    out = []
    push = heappush
    pop = heappop
    for _ in range(a[0]):
        n, m, s = a[p], a[p + 1], a[p + 2]
        p += 3
        hubs = a[p:p + s]
        p += s
        seg = a[p:p + 3 * m]
        p += 3 * m
        dist = [INF] * n
        if m >= 20 * n:
            # Dense / parallel roads: parallel target & weight lists.
            av = [[] for _ in range(n)]
            aw = [[] for _ in range(n)]
            for u, v, w in zip(seg[0::3], seg[1::3], seg[2::3]):
                av[u].append(v)
                aw[u].append(w)
            heap = sorted(hubs)
            for h in hubs:
                dist[h] = 0
            cnt = tot = 0
            while heap:
                x = pop(heap)
                d = x >> 13
                u = x & 8191
                if d != dist[u]:
                    continue
                cnt += 1
                tot += d
                for v, w in zip(av[u], aw[u]):
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
            out.append(f"{cnt} {tot}")
            continue
        adj = [[] for _ in range(n)]
        [adj[u].append((w << 13) | v)
         for u, v, w in zip(seg[0::3], seg[1::3], seg[2::3])]
        maxw = 99
        if m and max(seg[2:302:3]) <= 10:
            maxw = max(seg[2::3])
        if maxw <= 10:
            # Dial's algorithm, circular buckets.
            size = maxw + 1
            buckets = [[] for _ in range(size)]
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
            cnt = tot = 0
            cur = 0
            queued = s
            while queued:
                b = buckets[cur % size]
                if not b:
                    for off in range(1, size + 1):
                        if buckets[(cur + off) % size]:
                            cur += off
                            break
                    continue
                i = 0
                while i < len(b):
                    u = b[i]
                    i += 1
                    queued -= 1
                    if dist[u] != cur:
                        continue
                    cnt += 1
                    tot += cur
                    for e in adj[u]:
                        v = e & 8191
                        nd = cur + (e >> 13)
                        if nd < dist[v]:
                            dist[v] = nd
                            buckets[nd % size].append(v)
                            queued += 1
                b.clear()
                cur += 1
            out.append(f"{cnt} {tot}")
            continue
        heap = sorted(hubs)
        for h in hubs:
            dist[h] = 0
        cnt = tot = 0
        while heap:
            x = pop(heap)
            d = x >> 13
            u = x & 8191
            if d != dist[u]:
                continue
            cnt += 1
            tot += d
            for e in adj[u]:
                v = e & 8191
                nd = d + (e >> 13)
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << 13) | v)
        out.append(f"{cnt} {tot}")
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    lines = solve(data)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
