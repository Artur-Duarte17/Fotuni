from __future__ import annotations

"""Controlled synthetic global-retrieval benchmark; no private images are used."""

import argparse
import csv
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from torchvision.models import ResNet50_Weights, resnet50
from torchvision.transforms import Normalize, ToTensor


SEED = 20261214
SIDE = 224
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)
PALETTES = [
    ((232, 221, 197), (50, 83, 111), (196, 105, 69)),
    ((226, 210, 181), (81, 111, 74), (185, 153, 64)),
    ((204, 220, 225), (73, 93, 128), (182, 96, 105)),
    ((235, 227, 213), (115, 86, 123), (194, 126, 73)),
    ((216, 223, 202), (58, 117, 103), (209, 161, 85)),
    ((224, 213, 210), (118, 72, 83), (81, 138, 162)),
    ((220, 226, 232), (65, 91, 109), (202, 127, 101)),
    ((235, 218, 198), (96, 111, 79), (173, 93, 125)),
]


def make_scene(kind: str, family: int, variant: int, seed: int) -> Image.Image:
    rng = random.Random(seed)
    bg, primary, accent = PALETTES[family % len(PALETTES)]
    if variant % 2:
        size = (320, 200)
    else:
        size = (200, 320)
    w, h = size
    image = Image.new("RGB", size, bg)
    draw = ImageDraw.Draw(image)
    # Family-specific background layout and a stable visual signature.
    band = (family % 4 + 1) * (h // 12)
    draw.rectangle((0, h - band, w, h), fill=primary)
    cx = int(w * (0.22 + 0.08 * (family % 6)))
    cy = int(h * (0.22 + 0.07 * ((family * 3) % 6)))
    radius = max(11, min(w, h) // 11)
    if kind == "composition":
        # Same family has the same salient arrangement; variants change scale/position slightly.
        shift = (variant - 1) * max(2, min(w, h) // 35)
        draw.ellipse((cx - radius + shift, cy - radius, cx + radius + shift, cy + radius), fill=accent)
        draw.rectangle((int(w * .64), int(h * .18), int(w * .87), int(h * .52)), fill=primary)
        draw.line((int(w * .1), int(h * .68), int(w * .42), int(h * .68)), fill=accent, width=max(3, h // 28))
    elif kind == "sequence":
        # A stable scene with a small moving object, like adjacent frames.
        shift = (variant - 1) * max(3, w // 45)
        draw.rectangle((int(w * .62), int(h * .16), int(w * .83), int(h * .48)), fill=accent)
        draw.ellipse((cx + shift - radius, cy - radius, cx + shift + radius, cy + radius), fill=primary)
        draw.line((0, int(h * .58), w, int(h * .58)), fill=primary, width=max(3, h // 35))
    else:  # near-duplicate family before deterministic post-processing
        draw.rectangle((int(w * .58), int(h * .16), int(w * .83), int(h * .48)), fill=accent)
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=primary)
        draw.polygon([(int(w * .14), int(h * .72)), (int(w * .31), int(h * .5)), (int(w * .49), int(h * .72))], fill=accent)
    # Family code makes distractors distinct while remaining shape-based.
    for mark in range(family % 4 + 1):
        x = int((.08 + mark * .09) * w)
        draw.rectangle((x, int(.84 * h), x + max(4, w // 35), int(.84 * h) + max(4, h // 30)), fill=accent)
    return image


def make_benchmark(out: Path, families: int = 8, variants: int = 4) -> tuple[list[dict], list[dict]]:
    rng = random.Random(SEED)
    queries: list[dict] = []
    gallery: list[dict] = []
    for kind_idx, kind in enumerate(("composition", "sequence", "near_duplicate")):
        for family in range(families):
            base_seed = SEED + 1000 * kind_idx + family
            duplicate_base = make_scene(kind, family, 0, base_seed) if kind == "near_duplicate" else None
            for variant in range(variants):
                image = duplicate_base.copy() if duplicate_base is not None else make_scene(kind, family, variant, base_seed + variant)
                image_id = f"g-{kind}-{family:02d}-{variant:02d}"
                if kind == "near_duplicate":
                    # Query and gallery are different transforms of one generated source.
                    if variant == 0:
                        image = image.rotate(
                            2.5,
                            resample=Image.Resampling.BICUBIC,
                            expand=False,
                            fillcolor=PALETTES[family % len(PALETTES)][0],
                        )
                        image = ImageEnhance.Brightness(image).enhance(0.92)
                    elif variant == 1:
                        image = image.filter(ImageFilter.GaussianBlur(radius=0.35))
                    elif variant == 2:
                        crop = image.crop((int(image.width * .04), int(image.height * .04), int(image.width * .96), int(image.height * .96)))
                        image = crop.resize(image.size, Image.Resampling.BICUBIC)
                    else:
                        image = ImageEnhance.Color(image).enhance(0.82)
                path = out / "images" / f"{image_id}.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                image.save(path, format="PNG", optimize=False)
                record = {"image_id": image_id, "path": str(path), "kind": kind, "family": family}
                if variant == 0:
                    queries.append({**record, "query_id": f"q-{kind}-{family:02d}"})
                else:
                    gallery.append(record)
    # Stable permutation avoids ranking by generation order.
    rng.shuffle(gallery)
    return queries, gallery


def preprocess(image: Image.Image, method: str, imagenet_transform) -> torch.Tensor:
    image = image.convert("RGB")
    if method == "torchvision_center_crop":
        return imagenet_transform(image)
    if method == "stretch_224":
        prepared = image.resize((SIDE, SIDE), Image.Resampling.BILINEAR)
    elif method == "letterbox_224":
        scale = min(SIDE / image.width, SIDE / image.height)
        size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        resized = image.resize(size, Image.Resampling.BILINEAR)
        # Mean-color pad maps to approximately zero after ImageNet normalization.
        fill = tuple(round(channel * 255) for channel in MEAN)
        prepared = Image.new("RGB", (SIDE, SIDE), fill)
        prepared.paste(resized, ((SIDE - size[0]) // 2, (SIDE - size[1]) // 2))
    else:
        raise ValueError(f"Unknown preprocessing: {method}")
    return Normalize(MEAN, STD)(ToTensor()(prepared))


def extract(model, transform, rows: list[dict], method: str, device: torch.device) -> tuple[np.ndarray, float]:
    vectors = []
    start = time.perf_counter()
    with torch.inference_mode():
        for row in rows:
            with Image.open(row["path"]) as im:
                tensor = preprocess(im, method, transform).unsqueeze(0).to(device)
            vector = model(tensor).flatten(1)
            vector = torch.nn.functional.normalize(vector, p=2, dim=1)
            if not torch.isfinite(vector).all() or not torch.allclose(
                vector.norm(p=2, dim=1), torch.ones(vector.shape[0], device=device), atol=1e-5
            ):
                raise RuntimeError("Model produced a non-finite or non-normalized embedding")
            vectors.append(vector.cpu().numpy()[0].astype(np.float32))
    return np.stack(vectors), time.perf_counter() - start


def average_precision(ranked: list[str], relevant: set[str]) -> float:
    hits = 0
    total = 0.0
    for rank, image_id in enumerate(ranked, 1):
        if image_id in relevant:
            hits += 1
            total += hits / rank
    return total / len(relevant) if relevant else 0.0


def metrics(query_rows: list[dict], gallery_rows: list[dict], qv: np.ndarray, gv: np.ndarray, out: Path, method: str) -> dict:
    scores = qv @ gv.T
    per_kind: dict[str, list[dict]] = {}
    raw_path = out / f"rankings_{method}.csv"
    with raw_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=("method", "query_id", "kind", "rank", "gallery_id", "score", "relevant"))
        writer.writeheader()
        for qi, query in enumerate(query_rows):
            order = np.argsort(-scores[qi], kind="stable")
            ranked = [gallery_rows[j]["image_id"] for j in order]
            relevant = {r["image_id"] for r in gallery_rows if r["kind"] == query["kind"] and r["family"] == query["family"]}
            ap = average_precision(ranked, relevant)
            p10 = sum(item in relevant for item in ranked[:10]) / 10
            r10 = sum(item in relevant for item in ranked[:10]) / len(relevant)
            ndcg_dcg = sum((1 / np.log2(rank + 1)) for rank, item in enumerate(ranked[:10], 1) if item in relevant)
            ideal = sum((1 / np.log2(rank + 1)) for rank in range(1, min(10, len(relevant)) + 1))
            row = {"query_id": query["query_id"], "ap": ap, "p_at_10": p10, "r_at_10": r10, "ndcg_at_10": ndcg_dcg / ideal if ideal else 0.0}
            per_kind.setdefault(query["kind"], []).append(row)
            for rank, j in enumerate(order, 1):
                g = gallery_rows[j]
                writer.writerow({"method": method, "query_id": query["query_id"], "kind": query["kind"], "rank": rank, "gallery_id": g["image_id"], "score": f"{scores[qi, j]:.8f}", "relevant": int(g["image_id"] in relevant)})
    summary = {"method": method, "queries": len(query_rows), "gallery_images": len(gallery_rows), "by_kind": {}}
    for kind, rows in per_kind.items():
        summary["by_kind"][kind] = {key: float(np.mean([r[key] for r in rows])) for key in ("ap", "p_at_10", "r_at_10", "ndcg_at_10")}
    summary["overall"] = {key: float(np.mean([r[key] for rows in per_kind.values() for r in rows])) for key in ("ap", "p_at_10", "r_at_10", "ndcg_at_10")}
    if any(not 0.0 <= value <= 1.0 for value in summary["overall"].values()):
        raise RuntimeError(f"Invalid retrieval metric outside [0,1]: {summary['overall']}")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--families", type=int, default=8)
    parser.add_argument("--variants", type=int, default=4)
    args = parser.parse_args()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    random.seed(SEED)
    device = torch.device(args.device if args.device == "cpu" or torch.cuda.is_available() else "cpu")
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    weights = ResNet50_Weights.DEFAULT
    model = resnet50(weights=weights)
    model.fc = torch.nn.Identity()
    model.eval().to(device)
    queries, gallery = make_benchmark(out, args.families, args.variants)
    query_ids = {row["image_id"] for row in queries}
    gallery_ids = {row["image_id"] for row in gallery}
    if query_ids & gallery_ids:
        raise RuntimeError("Query image IDs must be disjoint from gallery image IDs")
    results = []
    timings = {}
    for method in ("torchvision_center_crop", "letterbox_224", "stretch_224"):
        qv, qt = extract(model, weights.transforms(), queries, method, device)
        gv, gt = extract(model, weights.transforms(), gallery, method, device)
        summary = metrics(queries, gallery, qv, gv, out, method)
        summary["query_embedding_seconds"] = qt
        summary["gallery_embedding_seconds"] = gt
        timings[method] = {"query_seconds": qt, "gallery_seconds": gt}
        results.append(summary)
    (out / "summary.json").write_text(json.dumps({"seed": SEED, "device": str(device), "torch": torch.__version__, "torchvision": __import__("torchvision").__version__, "weight_enum": str(weights), "weights_url": weights.url, "preprocessings": results}, indent=2), encoding="utf-8")
    print(json.dumps({"seed": SEED, "device": str(device), "queries": len(queries), "gallery": len(gallery), "summary": [{"method": x["method"], "overall": x["overall"], "by_kind": x["by_kind"]} for x in results]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
