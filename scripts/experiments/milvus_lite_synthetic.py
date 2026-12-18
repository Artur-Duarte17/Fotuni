"""Synthetic, scoped search benchmark for the local Milvus Lite runtime."""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import numpy as np
import psutil
from pymilvus import DataType, MilvusClient


def normalize(x: np.ndarray) -> np.ndarray:
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def pct(values: list[float]) -> dict[str, float]:
    return {f"p{p}": float(np.percentile(values, p)) for p in (50, 95, 99)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=20261216)
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--queries", type=int, default=96)
    ap.add_argument("--k", type=int, default=10)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    proc = psutil.Process()
    results = []
    for dim in (512, 2048):
        vectors = normalize(rng.standard_normal((args.n, dim), dtype=np.float32))
        tenants, events = np.arange(args.n) % 4, (np.arange(args.n) // 4) % 4
        queries = normalize(rng.standard_normal((args.queries, dim), dtype=np.float32))
        qtenant, qevent = rng.integers(0, 4, args.queries), rng.integers(0, 4, args.queries)
        path = args.output / f"milvus_lite_{dim}.db"
        client = MilvusClient(str(path))
        name = f"synth_{dim}_{args.seed}"
        if client.has_collection(name):
            client.drop_collection(name)
        schema = client.create_schema(auto_id=False, enable_dynamic_field=False)
        schema.add_field(field_name="id", datatype=DataType.INT64, is_primary=True)
        schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=dim)
        schema.add_field(field_name="tenant_id", datatype=DataType.INT64)
        schema.add_field(field_name="event_id", datatype=DataType.INT64)
        index_params = client.prepare_index_params()
        index_params.add_index(field_name="vector", index_type="HNSW", metric_type="COSINE", params={"M": 24, "efConstruction": 100})
        client.create_collection(collection_name=name, schema=schema, index_params=index_params)
        t0 = time.perf_counter()
        for start in range(0, args.n, 500):
            stop = min(start + 500, args.n)
            client.insert(collection_name=name, data=[{"id": int(i), "vector": vectors[i].tolist(), "tenant_id": int(tenants[i]), "event_id": int(events[i])} for i in range(start, stop)])
        ingest_ms = (time.perf_counter() - t0) * 1000
        latencies, recalls, leaks = [], [], 0
        for j, query in enumerate(queries):
            ids = np.flatnonzero((tenants == qtenant[j]) & (events == qevent[j]))
            exact = ids[np.argsort(-(vectors[ids] @ query), kind="stable")[:args.k]]
            expr = f"tenant_id == {int(qtenant[j])} and event_id == {int(qevent[j])}"
            t0 = time.perf_counter_ns()
            found = client.search(collection_name=name, data=[query.tolist()], anns_field="vector", filter=expr, limit=args.k,
                                  search_params={"metric_type": "COSINE", "params": {"ef": 64}}, output_fields=["tenant_id", "event_id"])[0]
            latencies.append((time.perf_counter_ns() - t0) / 1e6)
            found_ids = [int(row["id"]) for row in found]
            recalls.append(len(set(found_ids) & set(exact.tolist())) / args.k)
            leaks += sum(1 for row in found if row["entity"]["tenant_id"] != int(qtenant[j]) or row["entity"]["event_id"] != int(qevent[j]))
        results.append({"dimension": dim, "engine": "Milvus Lite 3.2.2 local file", "index": "HNSW M=24 efConstruction=100 ef=64",
                        "n": args.n, "queries": args.queries, "k": args.k, "ingest_and_insert_ms": ingest_ms,
                        "query_latency_ms": pct(latencies), "throughput_qps": 1000 / statistics.mean(latencies),
                        "recall_at_k": float(np.mean(recalls)), "scope_leak_count": leaks,
                        "process_rss_mib_after_load": proc.memory_info().rss / 1024**2,
                        "database_file_bytes": path.stat().st_size})
        client.close()
    output = {"seed": args.seed, "milvus_lite": "3.2.2", "pymilvus": "3.0.4", "data_license": "synthetic vectors; no external data/weights", "results": results}
    (args.output / "milvus_lite.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
