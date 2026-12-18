"""Exercise Fotuni ranking and compare pair decisions and clustering on mock faces."""

import json

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.cluster import AgglomerativeClustering, HDBSCAN
from sklearn.metrics import adjusted_rand_score

from retrieval.application.search import rank_face_index
from retrieval.domain.metrics import aggregate_metrics, summarize_rankings
from retrieval.domain.similarity import l2_normalize_matrix

CALIBRATION_SEED = 22871
TEST_SEED = 22872
PAIR_THRESHOLDS = np.r_[0.35, np.arange(0.55, 0.996, 0.005)]
CLUSTER_THRESHOLDS = (0.70, 0.78, 0.84, 0.90, 0.95, 0.98)


def ranking_result():
    query = np.array([3.0, 0.0])
    # The first occurrence of "a" has a weaker face. "missed" stays in ground truth.
    image_ids = ["a", "source", "false", "b", "a", "below", "same_hash"]
    scores = np.array([0.8125, 1.0, 0.875, 0.75, 0.9375, 0.5, 1.0])
    vectors = np.column_stack([scores, np.sqrt(1 - scores**2)]) * 2
    metadata = pd.DataFrame({
        "image_id": image_ids,
        "image_path": [f"{image_id}.jpg" for image_id in image_ids],
        "face_id": [f"face-{row}" for row in range(len(image_ids))],
        "bbox_x1": 0, "bbox_y1": 0, "bbox_x2": 10, "bbox_y2": 10,
    })
    exclusions = {"source", "same_hash"}
    ranking = rank_face_index(query, vectors, metadata, topk=None, threshold=0.75,
                              excluded_image_ids=exclusions)
    absent = rank_face_index(-query, vectors, metadata, topk=None, threshold=0.75,
                             excluded_image_ids=exclusions)
    summary = summarize_rankings(
        {"present": ranking.image_id.tolist(), "absent": absent.image_id.tolist()},
        {"present": {"a", "b", "missed"}, "absent": set()},
        ks=(3, 5),
    )
    return ranking, summary, aggregate_metrics(summary, "face_mock")


def sample(seed):
    rng = np.random.default_rng(seed)
    # Twelve identities in six disjoint two-identity blocks. A shared direction
    # within each block creates hard negatives. The second mode bends toward
    # that direction and produces variable within-identity dispersion.
    basis, _ = np.linalg.qr(rng.normal(size=(512, 18)))
    centers = basis[:, :12].T
    shared = np.repeat(basis[:, 12:].T, 2, axis=0)
    identities = np.repeat(np.arange(12), 8)
    modes = np.tile(np.repeat([0.25, 0.85], 4), 12)[:, None]
    noise = rng.normal(scale=0.014, size=(len(identities), 512))
    vectors = l2_normalize_matrix(
        centers[identities] * (1 - modes / 2) + shared[identities] * modes + noise
    )
    return identities, np.clip(vectors @ vectors.T, -1.0, 1.0)


def pair_counts(truth, decisions):
    return {
        "tp": int(np.count_nonzero(truth & decisions)),
        "fp": int(np.count_nonzero(~truth & decisions)),
        "fn": int(np.count_nonzero(truth & ~decisions)),
        "tn": int(np.count_nonzero(~truth & ~decisions)),
    }


def verification(truth, scores, threshold):
    counts = pair_counts(truth, scores >= threshold)
    tp, fp, fn, tn = (counts[key] for key in ("tp", "fp", "fn", "tn"))
    return {**counts, "threshold": float(threshold), "tar": tp / (tp + fn),
            "fmr": fp / (fp + tn)}


def clustering(identities, similarities, method, parameter):
    distances = 1 - similarities
    np.fill_diagonal(distances, 0.0)
    if method == "components":
        _, labels = connected_components(csr_matrix(similarities >= parameter), directed=False)
    elif method == "complete":
        labels = AgglomerativeClustering(
            n_clusters=None, distance_threshold=1 - parameter, metric="precomputed",
            linkage="complete",
        ).fit_predict(distances)
    else:
        labels = HDBSCAN(min_cluster_size=parameter, min_samples=3,
                         metric="precomputed").fit_predict(distances)
    row, col = np.triu_indices(len(labels), k=1)
    matched = (labels[row] == labels[col]) & (labels[row] >= 0)
    counts = pair_counts(identities[row] == identities[col], matched)
    tp, fp, fn = (counts[key] for key in ("tp", "fp", "fn"))
    # Evaluate abstentions as singleton clusters for ARI.
    labels_with_singletons = np.where(labels >= 0, labels, -(np.arange(len(labels)) + 1))
    return {
        **counts,
        "parameter": parameter,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn),
        "ari": float(adjusted_rand_score(identities, labels_with_singletons)),
        "unassigned": int(np.count_nonzero(labels < 0)),
    }


def main():
    ranking, summary, aggregate = ranking_result()
    cal_labels, cal_scores = sample(CALIBRATION_SEED)
    test_labels, test_scores = sample(TEST_SEED)
    r, c = np.triu_indices(len(cal_labels), k=1)
    cal_truth = cal_labels[r] == cal_labels[c]
    test_truth = test_labels[r] == test_labels[c]
    calibration = [verification(cal_truth, cal_scores[r, c], t) for t in PAIR_THRESHOLDS]
    chosen = max((run for run in calibration if run["fmr"] <= 0.01),
                 key=lambda run: (run["tar"], -run["fmr"], run["threshold"]))
    clusters = {}
    for method, grid in (("components", CLUSTER_THRESHOLDS), ("complete", CLUSTER_THRESHOLDS),
                         ("hdbscan", (4, 6, 8, 10))):
        runs = [clustering(cal_labels, cal_scores, method, p) for p in grid]
        selected = max(runs, key=lambda run: (run["precision"] >= 0.95, run["recall"]
                                             if run["precision"] >= 0.95 else run["precision"],
                                             run["precision"]))
        clusters[method] = {
            "calibration": selected,
            "test": clustering(test_labels, test_scores, method, selected["parameter"]),
        }
    print(json.dumps({
        "ranking": ranking[["rank", "image_id", "score", "matched_face_id"]].to_dict("records"),
        "queries": summary.to_dict("records"),
        "aggregate": aggregate.to_dict("records")[0],
        "pair_calibration": chosen,
        "pair_test": verification(test_truth, test_scores[r, c], chosen["threshold"]),
        "pair_test_cli_threshold_for_reference": verification(test_truth, test_scores[r, c], 0.35),
        "clustering": clusters,
    }, indent=2))


if __name__ == "__main__":
    main()
