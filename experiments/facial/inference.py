"""CPU pilot on rendered Face Synthetics images for non-commercial research."""

import argparse
import contextlib
import io
import json
import sys
from collections import defaultdict
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import cv2
import numpy as np
import onnxruntime as ort
from insightface.model_zoo.arcface_onnx import ArcFaceONNX
from insightface.model_zoo.scrfd import SCRFD
from insightface.utils.face_align import norm_crop

from retrieval.domain.similarity import l2_normalize_matrix

SIZES = (512, 128, 64)
CONFIDENCE = 0.5


def cpu_session(path):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def detection_models(root):
    path = root / "det_10g.onnx"
    scrfd = SCRFD(str(path), session=cpu_session(path))
    scrfd.prepare(0, input_size=(640, 640))
    yunet = cv2.FaceDetectorYN.create(str(root / "yunet.onnx"), "", (512, 512),
                                      CONFIDENCE, 0.3, 5000)

    def detect_scrfd(image):
        rows, landmarks = scrfd.detect(image, threshold=CONFIDENCE)
        return rows[:, :4], landmarks

    def detect_yunet(image):
        _, rows = yunet.detect(image)
        if rows is None:
            return np.empty((0, 4)), None
        boxes = np.column_stack((rows[:, :2], rows[:, :2] + rows[:, 2:4]))
        return boxes, rows[:, 4:14].reshape(-1, 5, 2)

    return {"scrfd": detect_scrfd, "yunet": detect_yunet}


def variants(image, points):
    for side in SIZES:
        start = (512 - side) // 2
        canvas = np.zeros_like(image)
        canvas[start:start + side, start:start + side] = cv2.resize(
            image, (side, side), interpolation=cv2.INTER_AREA
        )
        yield side, canvas, points * (side / 512) + start


def landmarks_from_archive(archive, name):
    points = np.loadtxt(io.BytesIO(archive.read(name.replace(".png", "_ldmks.txt"))))
    pupils = points[68:70][np.argsort(points[68:70, 0])]
    mouth = points[[48, 54]]
    mouth = mouth[np.argsort(mouth[:, 0])]
    return np.vstack((pupils, points[30], mouth))


def measure_detection(detector, image, target):
    start = perf_counter()
    boxes, points = detector(image)
    elapsed = (perf_counter() - start) * 1000
    midpoint = target[:2].mean(axis=0)
    contains = np.all((boxes[:, :2] <= midpoint) & (midpoint <= boxes[:, 2:4]), axis=1)
    eye_distance = np.linalg.norm(target[0] - target[1])
    if not contains.any():
        return elapsed, None, len(boxes), eye_distance
    near = np.flatnonzero(contains)
    centers = (boxes[near, :2] + boxes[near, 2:4]) / 2
    index = near[np.argmin(np.linalg.norm(centers - midpoint, axis=1))]
    nme = np.linalg.norm(points[index] - target, axis=1).mean() / eye_distance
    return elapsed, float(nme), len(boxes), eye_distance


def detection_summary(records):
    times, errors, boxes, eye_distances = zip(*records)
    matched = [error for error in errors if error is not None]
    return {
        "matched": len(matched), "frames": len(records), "boxes_total": sum(boxes),
        "median_interocular_px": float(np.median(eye_distances)),
        "median_landmark_error_matched": float(np.median(matched)) if matched else None,
        "ms_p50_p95": np.percentile(times, [50, 95]).tolist(),
    }


def recognition_summary(gallery, query, timings):
    scores = l2_normalize_matrix(np.array(query)) @ l2_normalize_matrix(np.array(gallery)).T
    order = np.argsort(-scores, axis=1, kind="stable")
    expected = np.arange(len(query))[:, None]
    return {
        "top1_same_render": int(np.count_nonzero(order[:, :1] == expected)),
        "top5_same_render": int(np.count_nonzero((order[:, :5] == expected).any(axis=1))),
        "queries": len(query), "query_ms_p50_p95": np.percentile(timings, [50, 95]).tolist(),
        "dimension": len(gallery[0]),
    }


def run(root):
    cv2.setNumThreads(1)
    detectors = detection_models(root)
    arc_path = root / "w600k_r50.onnx"
    arcface = ArcFaceONNX(str(arc_path), session=cpu_session(arc_path))
    sface = cv2.FaceRecognizerSF.create(str(root / "sface.onnx"), "")
    recognizers = {"arcface": arcface.get_feat, "sface": sface.feature}
    detections = defaultdict(list)
    features = defaultdict(list)
    timings = defaultdict(list)
    with ZipFile(root / "dataset_100.zip") as archive:
        filenames = sorted(name for name in archive.namelist()
                           if name.endswith(".png") and not name.endswith("_seg.png"))
        for row, name in enumerate([filenames[0], *filenames]):
            pixels = np.frombuffer(archive.read(name), np.uint8)
            image = cv2.imdecode(pixels, cv2.IMREAD_COLOR)
            points = landmarks_from_archive(archive, name)
            if image is None or image.shape != (512, 512, 3) or not np.isfinite(points).all():
                raise ValueError(f"Unexpected image or landmark format in {name}")
            for side, frame, target in variants(image, points):
                for key, detector in detectors.items():
                    detection = measure_detection(detector, frame, target)
                    if row:
                        detections[key, side].append(detection)
                if side == 128:
                    continue
                # Supply the same annotated geometry to both recognizers.
                crop = norm_crop(frame, landmark=target.astype(np.float32))
                for key, recognize in recognizers.items():
                    start = perf_counter()
                    feature = recognize(crop).flatten().copy()
                    elapsed = (perf_counter() - start) * 1000
                    if row:
                        features[key, side].append(feature)
                        timings[key, side].append(elapsed)
    return {
        "opencv": cv2.__version__, "onnxruntime": ort.__version__,
        "detection": {f"{key}_{side}": detection_summary(records)
                      for (key, side), records in detections.items()},
        "recognition": {key: recognition_summary(features[key, 512], features[key, 64],
                                                 timings[key, 64]) for key in recognizers},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    args = parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        result = run(args.artifacts)
    print(json.dumps(result, indent=2))
