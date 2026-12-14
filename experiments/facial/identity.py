"""Evaluate verification and photo ranking on identity-labeled digital renders."""

import argparse
import contextlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from insightface.model_zoo.arcface_onnx import ArcFaceONNX

from inference import cpu_session
from retrieval.application.search import rank_face_index
from retrieval.domain.metrics import aggregate_metrics, summarize_rankings
from retrieval.domain.similarity import l2_normalize_matrix
from synthetic import verification

SEED = 22873
IDENTITIES = np.arange(100000, 100024)


def embeddings(root, model):
    vectors = []
    for identity in IDENTITIES:
        for view in range(5):
            path = root / "digiface" / str(identity) / f"{view}.png"
            pixels = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if pixels is None:
                raise ValueError(f"Unable to read {path}")
            if pixels.shape[:2] != (112, 112):
                pixels = cv2.resize(pixels, (112, 112), interpolation=cv2.INTER_AREA)
            vectors.append(model(pixels).flatten().copy())
    return l2_normalize_matrix(np.array(vectors)).reshape(len(IDENTITIES), 5, -1)


def evaluate_split(vectors, identities, threshold=None):
    gallery = vectors[:, :3].reshape(len(identities) * 3, -1)
    queries = vectors[:, 3:].reshape(len(identities) * 2, -1)
    gallery_labels = np.repeat(identities, 3)
    query_labels = np.repeat(identities, 2)
    truth = (query_labels[:, None] == gallery_labels).ravel()
    scores = np.clip(queries @ gallery.T, -1, 1).ravel()
    if threshold is None:
        grid = np.linspace(-1.0, 1.0, 401)
        candidates = [verification(truth, scores, t) for t in grid]
        return max((row for row in candidates if row["fmr"] <= 0.01),
                   key=lambda row: (row["tar"], -row["fmr"], row["threshold"]))
    image_ids = [f"{label}/{row % 3}" for row, label in enumerate(gallery_labels)]
    meta = pd.DataFrame({
        "image_id": image_ids, "image_path": image_ids, "face_id": image_ids,
        "bbox_x1": 0, "bbox_y1": 0, "bbox_x2": 112, "bbox_y2": 112,
    })
    results = {"verification": verification(truth, scores, threshold)}
    # Report ranking with every candidate and with the frozen model-specific threshold.
    for name, cutoff in (("full", -1.0), ("filtered", threshold)):
        rankings, relevance = {}, {}
        for query_index, query in enumerate(queries):
            query_id = str(query_index)
            ranked = rank_face_index(query, gallery, meta, topk=None, threshold=cutoff)
            rankings[query_id] = ranked.image_id.tolist()
            relevance[query_id] = set(meta.loc[gallery_labels == query_labels[query_index], "image_id"])
        summary = summarize_rankings(rankings, relevance, ks=(1, 3, 5))
        results[name] = aggregate_metrics(summary, name).to_dict("records")[0]
    return results


def run(root):
    cv2.setNumThreads(1)
    arc_path = root / "w600k_r50.onnx"
    arcface = ArcFaceONNX(str(arc_path), session=cpu_session(arc_path))
    sface = cv2.FaceRecognizerSF.create(str(root / "sface.onnx"), "")
    calibration, test = np.random.default_rng(SEED).permutation(len(IDENTITIES)).reshape(2, -1)
    results = {}
    for name, model in (("arcface", arcface.get_feat), ("sface", sface.feature)):
        vectors = embeddings(root, model)
        chosen = evaluate_split(vectors[calibration], IDENTITIES[calibration])
        result = evaluate_split(vectors[test], IDENTITIES[test], chosen["threshold"])
        results[name] = {"calibration": chosen, "test": result}
    return {"seed": SEED, "num_identities_per_split": len(calibration), "models": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    args = parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        result = run(args.artifacts)
    print(json.dumps(result, indent=2))
