from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torchvision import transforms
from torchvision.models import ResNet50_Weights, resnet50

EXPERIMENTS = Path(__file__).resolve().parent
sys.path.insert(0, str(EXPERIMENTS))
from global_preprocessing_synthetic import SEED, make_benchmark, metrics

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def batched_embeddings(model, preprocess, rows, device, mode):
    chunks = []
    start = time.perf_counter()
    with torch.inference_mode():
        for offset in range(0, len(rows), 8):
            batch_rows = rows[offset:offset + 8]
            tensors = []
            for row in batch_rows:
                with Image.open(row["path"]) as image:
                    tensors.append(preprocess(image.convert("RGB")))
            inputs = torch.stack(tensors).to(device)
            if mode == "resnet":
                features = model(inputs).flatten(1)
            elif mode == "dinov2":
                features = model.forward_features(inputs)["x_norm_clstoken"]
            elif mode == "clip":
                features = model.encode_image(inputs)
            else:
                raise ValueError(mode)
            chunks.append(torch.nn.functional.normalize(features.float(), p=2, dim=1).cpu().numpy())
    result = np.concatenate(chunks).astype(np.float32)
    norms = np.linalg.norm(result, axis=1)
    if not np.isfinite(result).all() or not np.allclose(norms, 1.0, atol=1e-5):
        raise RuntimeError("Model produced non-finite or non-normalized embeddings")
    return result, time.perf_counter() - start


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--dinov2-repo", type=Path, required=True)
    parser.add_argument("--clip-repo", type=Path, required=True)
    args = parser.parse_args()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    torch.set_num_threads(4)
    device = torch.device("cpu")
    queries, gallery = make_benchmark(out, families=8, variants=4)
    query_ids = {row["image_id"] for row in queries}
    gallery_ids = {row["image_id"] for row in gallery}
    if query_ids & gallery_ids:
        raise RuntimeError("Query image IDs must be disjoint from gallery image IDs")
    if len(queries) != 24 or len(gallery) != 72:
        raise RuntimeError(f"Unexpected benchmark size: {len(queries)} queries, {len(gallery)} gallery images")
    results = []
    run_meta = {"seed": SEED, "device": "cpu", "batch_size": 8, "torch": torch.__version__, "torchvision": __import__("torchvision").__version__, "models": []}

    # Existing Fotuni baseline with official Torchvision ImageNet V2 inference transform.
    resnet_weights = ResNet50_Weights.DEFAULT
    resnet = resnet50(weights=resnet_weights)
    resnet.fc = torch.nn.Identity()
    resnet.eval().to(device)
    prep = resnet_weights.transforms()
    qv, qt = batched_embeddings(resnet, prep, queries, device, "resnet")
    gv, gt = batched_embeddings(resnet, prep, gallery, device, "resnet")
    summary = metrics(queries, gallery, qv, gv, out, "resnet50_imagenet_v2_default")
    summary["query_embedding_seconds"] = qt
    summary["gallery_embedding_seconds"] = gt
    results.append(summary)
    run_meta["models"].append({"name": "ResNet50 IMAGENET1K_V2", "dimension": int(qv.shape[1]), "preprocessing": "torchvision default weights.transforms()", "weights_url": resnet_weights.url, "query_seconds": qt, "gallery_seconds": gt})

    # Official DINOv2 small backbone, CLS-token descriptor, ImageNet normalization.
    dino = torch.hub.load(str(args.dinov2_repo.resolve()), "dinov2_vits14", source="local", pretrained=True, trust_repo=True)
    dino.eval().to(device)
    dino_prep = transforms.Compose([
        transforms.Resize(256, interpolation=transforms.InterpolationMode.BICUBIC),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    qv, qt = batched_embeddings(dino, dino_prep, queries, device, "dinov2")
    gv, gt = batched_embeddings(dino, dino_prep, gallery, device, "dinov2")
    summary = metrics(queries, gallery, qv, gv, out, "dinov2_vits14_clstoken")
    summary["query_embedding_seconds"] = qt
    summary["gallery_embedding_seconds"] = gt
    results.append(summary)
    run_meta["models"].append({"name": "DINOv2 ViT-S/14", "dimension": int(qv.shape[1]), "preprocessing": "resize short edge 256, center crop 224, ImageNet mean/std", "weights_url": "https://dl.fbaipublicfiles.com/dinov2/dinov2_vits14/dinov2_vits14_pretrain.pth", "query_seconds": qt, "gallery_seconds": gt, "license_record": "upstream README states code and model weights Apache-2.0"})

    # OpenAI CLIP ViT-B/32 image tower. The model-specific official preprocessing is used.
    sys.path.insert(0, str(args.clip_repo.resolve()))
    import clip
    clip_model, clip_prep = clip.load("ViT-B/32", device=device, jit=False, download_root=str(out / "cache" / "clip"))
    clip_model.eval()
    qv, qt = batched_embeddings(clip_model, clip_prep, queries, device, "clip")
    gv, gt = batched_embeddings(clip_model, clip_prep, gallery, device, "clip")
    summary = metrics(queries, gallery, qv, gv, out, "clip_vit_b32")
    summary["query_embedding_seconds"] = qt
    summary["gallery_embedding_seconds"] = gt
    results.append(summary)
    run_meta["models"].append({"name": "OpenAI CLIP ViT-B/32 image encoder", "dimension": int(qv.shape[1]), "preprocessing": "OpenAI clip.load() default preprocessing", "weights_url": "https://openaipublic.azureedge.net/clip/models/40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af/ViT-B-32.pt", "query_seconds": qt, "gallery_seconds": gt, "license_record": "upstream repository LICENSE is MIT; commercial eligibility of training data and model deployment terms were not separately established"})

    run_meta["results"] = results
    (out / "candidate_summary.json").write_text(json.dumps(run_meta, indent=2), encoding="utf-8")
    print(json.dumps({"models": [{"name": x["method"], "overall": x["overall"], "by_kind": x["by_kind"]} for x in results], "timings": [{"name": x["name"], "dimension": x["dimension"], "query_seconds": x["query_seconds"], "gallery_seconds": x["gallery_seconds"]} for x in run_meta["models"]]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
