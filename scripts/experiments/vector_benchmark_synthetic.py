"""Local, synthetic exact-vs-ANN retrieval benchmark for Fotuni research.

Writes all generated vectors and raw results to an external output directory.
Requires NumPy and faiss-cpu. No Fotuni data, models, or indexes are read.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import statistics
import time
from pathlib import Path

import faiss
import numpy as np


def normalize(x: np.ndarray) -> np.ndarray:
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def percentile_ms(values: list[float]) -> dict[str, float]:
    return {f"p{p}": float(np.percentile(values, p)) for p in (50, 95, 99)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261214)
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument("--queries", type=int, default=96)
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    faiss.omp_set_num_threads(args.threads)
    rng = np.random.default_rng(args.seed)
    rows: list[dict[str, object]] = []
    run_info: dict[str, object] = {
        "seed": args.seed, "n_per_dimension": args.n,
        "queries_per_dimension": args.queries, "k": args.k,
        "threads": args.threads, "python": platform.python_version(),
        "platform": platform.platform(), "numpy": np.__version__,
        "faiss": faiss.__version__, "faiss_compile_options": faiss.get_compile_options(),
        "metric": "cosine similarity via inner product over L2-normalized float32 vectors",
        "synthetic_scope": "16 independent tenant/event partitions; each query searches only its assigned partition",
        "data_license": "synthetic generated vectors; no external dataset or model weights",
    }

    for dim in (512, 2048):
        base = normalize(rng.standard_normal((args.n, dim), dtype=np.float32))
        tenants = np.arange(args.n) % 4
        events = (np.arange(args.n) // 4) % 4
        # Query partition is explicit and search is run only against that partition.
        q_tenants = rng.integers(0, 4, size=args.queries)
        q_events = rng.integers(0, 4, size=args.queries)
        queries = normalize(rng.standard_normal((args.queries, dim), dtype=np.float32))
        exact_ids: list[np.ndarray] = []
        exact_ms: list[float] = []
        selected: list[np.ndarray] = []
        for i, query in enumerate(queries):
            ids = np.flatnonzero((tenants == q_tenants[i]) & (events == q_events[i]))
            selected.append(ids)
            t0 = time.perf_counter_ns()
            sims = base[ids] @ query
            exact_ids.append(ids[np.argsort(-sims, kind="stable")[:args.k]])
            exact_ms.append((time.perf_counter_ns() - t0) / 1e6)
        rows.append({"dimension": dim, "method": "numpy_exact_scoped", "recall_at_k": 1.0,
                     "latency_ms": percentile_ms(exact_ms), "throughput_qps": 1000 / statistics.mean(exact_ms),
                     "scope_leak_count": 0, "index_build_ms": 0.0})

        # Search each explicit tenant/event partition independently. This is the
        # isolation strategy for this library-only benchmark, not post-filtering.
        for method in ("hnsw", "ivf_flat"):
            ann_ids: list[np.ndarray] = []
            ann_ms: list[float] = []
            build_ms: list[float] = []
            leak_count = 0
            shard_indexes: dict[tuple[int, int], object] = {}
            for tenant in range(4):
                for event in range(4):
                    ids = np.flatnonzero((tenants == tenant) & (events == event))
                    xb = np.ascontiguousarray(base[ids])
                    if method == "hnsw":
                        index = faiss.IndexHNSWFlat(dim, 24, faiss.METRIC_INNER_PRODUCT)
                        index.hnsw.efConstruction = 100
                        index.hnsw.efSearch = 64
                    else:
                        quantizer = faiss.IndexFlatIP(dim)
                        index = faiss.IndexIVFFlat(quantizer, dim, min(32, max(1, len(ids) // 40)), faiss.METRIC_INNER_PRODUCT)
                        index.nprobe = min(8, index.nlist)
                    t0 = time.perf_counter_ns()
                    if method == "ivf_flat":
                        index.train(xb)
                    index.add(xb)
                    build_ms.append((time.perf_counter_ns() - t0) / 1e6)
                    shard_indexes[(tenant, event)] = (index, ids)
            for i, query in enumerate(queries):
                index, ids = shard_indexes[(int(q_tenants[i]), int(q_events[i]))]
                t0 = time.perf_counter_ns()
                _, local = index.search(query.reshape(1, -1), args.k)
                ann_ms.append((time.perf_counter_ns() - t0) / 1e6)
                found = ids[local[0][local[0] >= 0]]
                ann_ids.append(found)
                leak_count += int(np.count_nonzero((tenants[found] != q_tenants[i]) | (events[found] != q_events[i])))
            recall = np.mean([
                len(set(a.tolist()) & set(e.tolist())) / args.k
                for a, e in zip(ann_ids, exact_ids)
            ])
            rows.append({"dimension": dim, "method": method, "recall_at_k": float(recall),
                         "latency_ms": percentile_ms(ann_ms), "throughput_qps": 1000 / statistics.mean(ann_ms),
                         "scope_leak_count": leak_count, "index_build_ms": float(sum(build_ms))})

    with (args.output / "metrics.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["dimension", "method", "recall_at_k", "latency_ms", "throughput_qps", "scope_leak_count", "index_build_ms"])
        writer.writeheader()
        writer.writerows(rows)
    run_info["results"] = rows
    (args.output / "run.json").write_text(json.dumps(run_info, indent=2), encoding="utf-8")
    print(json.dumps(run_info, indent=2))


if __name__ == "__main__":
    main()
