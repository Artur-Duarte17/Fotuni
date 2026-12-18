"""Synthetic, scoped search smoke benchmark for Qdrant's embedded local mode."""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import numpy as np
import psutil
from qdrant_client import QdrantClient, models


def normalize(x: np.ndarray) -> np.ndarray:
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def pct(values: list[float]) -> dict[str, float]:
    return {f"p{p}": float(np.percentile(values, p)) for p in (50, 95, 99)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--queries", type=int, default=96)
    ap.add_argument("--k", type=int, default=10)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed + 1)
    proc = psutil.Process()
    all_rows = []
    for dim in (512, 2048):
        vectors = normalize(rng.standard_normal((args.n, dim), dtype=np.float32))
        tenants = np.arange(args.n) % 4
        events = (np.arange(args.n) // 4) % 4
        queries = normalize(rng.standard_normal((args.queries, dim), dtype=np.float32))
        qtenant, qevent = rng.integers(0, 4, args.queries), rng.integers(0, 4, args.queries)
        client = QdrantClient(location=":memory:")
        name = f"synthetic_{dim}"
        client.create_collection(name, vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE))
        t0 = time.perf_counter()
        batch = 512
        for start in range(0, args.n, batch):
            stop = min(start + batch, args.n)
            client.upsert(name, points=[models.PointStruct(id=i, vector=vectors[i].tolist(), payload={"tenant_id": int(tenants[i]), "event_id": int(events[i])}) for i in range(start, stop)])
        ingest_ms = (time.perf_counter() - t0) * 1000
        query_ms, recalls, leaks = [], [], 0
        for j, q in enumerate(queries):
            ids = np.flatnonzero((tenants == qtenant[j]) & (events == qevent[j]))
            exact = ids[np.argsort(-(vectors[ids] @ q), kind="stable")[:args.k]]
            flt = models.Filter(must=[
                models.FieldCondition(key="tenant_id", match=models.MatchValue(value=int(qtenant[j]))),
                models.FieldCondition(key="event_id", match=models.MatchValue(value=int(qevent[j]))),
            ])
            start = time.perf_counter_ns()
            found = client.query_points(collection_name=name, query=q.tolist(), query_filter=flt, limit=args.k).points
            query_ms.append((time.perf_counter_ns() - start) / 1e6)
            found_ids = [int(p.id) for p in found]
            recalls.append(len(set(found_ids) & set(exact.tolist())) / args.k)
            leaks += sum(1 for p in found if p.payload.get("tenant_id") != int(qtenant[j]) or p.payload.get("event_id") != int(qevent[j]))
        all_rows.append({"dimension": dim, "engine": "Qdrant local in-memory mode", "n": args.n,
                         "queries": args.queries, "k": args.k, "ingest_ms": ingest_ms,
                         "latency_ms": pct(query_ms), "throughput_qps": 1000 / statistics.mean(query_ms),
                         "recall_at_k": float(np.mean(recalls)), "scope_leak_count": leaks,
                         "process_rss_mib_after_load": proc.memory_info().rss / 1024**2,
                         "index_kind": "embedded local mode; server HNSW configuration not benchmarked"})
        client.close()
    result = {"input_seed": args.seed, "effective_seed": args.seed + 1,
              "license_data": "synthetic generated vectors only",
              "qdrant_client": "1.15.1", "results": all_rows}
    (args.output / "qdrant_local.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
