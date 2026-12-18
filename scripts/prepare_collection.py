from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from project_paths import OUTPUTS_DIR
from retrieval.adapters.manifest import write_run_manifest
from retrieval.adapters.drive_checkpoint import CHECKPOINT_FILE
from retrieval.adapters.drive_photos import DRIVE_PAUSE_EXIT, INVENTORY, folder_id, list_drive_photos, read_drive_inventory
from retrieval.adapters.files import IMAGE_EXTS
from retrieval.adapters.preparation_progress import update_progress


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create face and global indexes for a folder of photographs."
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--input-dir", type=Path)
    source.add_argument("--drive-link")
    parser.add_argument("--collection-name", default=None, help="Display name in the local application")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUTS_DIR / "collections" / "default",
    )
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    parser.add_argument("--det-size", type=int, default=640)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-images", type=int, default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume-drive", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--app-job", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.input_dir is None and args.drive_link is None:
        job_dir = os.environ.get("CIBIR_PROGRESS_DIR") if args.app_job else None
        if not job_dir:
            parser.error("informe --input-dir ou --drive-link")
        args.output_dir = Path(job_dir)
    return args


def load_app_job(args: argparse.Namespace) -> None:
    from retrieval.adapters.album_store import INCOMPLETE_MARKER, _read_json

    marker = _read_json(args.output_dir / INCOMPLETE_MARKER)
    name = marker.get("name")
    device = marker.get("device")
    photo_dir = marker.get("photo_dir")
    drive_link = marker.get("drive_link")
    max_images = marker.get("max_images")
    if not isinstance(name, str) or not name.strip() or device not in ("cpu", "cuda"):
        raise ValueError("Nome ou dispositivo inválido no estado salvo da preparação.")
    if bool(photo_dir) == bool(drive_link):
        raise ValueError("O estado salvo precisa indicar uma pasta ou um link do Drive.")
    if photo_dir and not isinstance(photo_dir, str):
        raise ValueError("Pasta inválida no estado salvo da preparação.")
    if drive_link:
        if not isinstance(drive_link, str):
            raise ValueError("Link inválido no estado salvo da preparação.")
        folder_id(drive_link)
    if max_images is not None and (type(max_images) is not int or max_images <= 0):
        raise ValueError("Limite de fotos inválido no estado salvo da preparação.")
    args.collection_name = name
    args.device = device
    args.input_dir = Path(photo_dir) if photo_dir else None
    args.drive_link = drive_link
    args.max_images = max_images


def build_commands(
    *,
    python_executable: str,
    input_dir: Path,
    output_dir: Path,
    device: str,
    det_size: int,
    batch_size: int,
    workers: int,
    max_images: int | None,
    drive_inventory: Path | None = None,
) -> list[list[str]]:
    face_command = [
        python_executable,
        str(ROOT / "scripts" / "face" / "01_index_faces.py"),
        "--input-dir",
        str(input_dir),
        "--output-dir",
        str(output_dir / "face"),
        "--device",
        device,
        "--det-size",
        str(det_size),
        "--no-identity-from-parent",
    ]
    global_command = [
        python_executable,
        str(ROOT / "scripts" / "global" / "01_index_global_resnet.py"),
        "--input-dir",
        str(input_dir),
        "--output-dir",
        str(output_dir / "global"),
        "--device",
        device,
        "--batch-size",
        str(batch_size),
        "--workers",
        str(workers),
        "--no-label-from-parent",
    ]
    if max_images is not None:
        face_command.extend(["--max-images", str(max_images)])
        global_command.extend(["--max-images", str(max_images)])
    if drive_inventory is not None:
        for command in (face_command, global_command):
            command.extend(["--drive-inventory", str(drive_inventory)])
    return [face_command, global_command]


def protected_outputs(output_dir: Path) -> list[Path]:
    return [
        output_dir / "face" / "face_embeddings.npy",
        output_dir / "face" / "face_metadata.csv",
        output_dir / "global" / "global_embeddings.npy",
        output_dir / "global" / "global_metadata.csv",
        output_dir / "collection_manifest.json",
    ]


def prepare(args: argparse.Namespace) -> int:
    output_dir = args.output_dir.resolve()
    drive_link = getattr(args, "drive_link", None)
    input_dir = args.input_dir.resolve() if args.input_dir is not None else None
    if input_dir is not None and not input_dir.is_dir():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")
    if args.det_size <= 0 or args.batch_size <= 0 or args.workers <= 0:
        raise ValueError("det-size, batch-size and workers must be positive")
    if args.max_images is not None and args.max_images <= 0:
        raise ValueError("max-images must be positive")
    if input_dir is not None and (output_dir == input_dir or input_dir in output_dir.parents):
        raise ValueError("Output directory cannot be inside the input photo directory")

    existing = [path for path in protected_outputs(output_dir) if path.exists()]
    if existing and not args.overwrite:
        joined = ", ".join(str(path) for path in existing)
        raise FileExistsError(f"Collection outputs already exist; use --overwrite: {joined}")

    output_dir.mkdir(parents=True, exist_ok=True)
    inventory = output_dir / INVENTORY if drive_link else None
    if inventory is not None and args.resume_drive and inventory.is_file():
        paths, _ = read_drive_inventory(output_dir)
        if not paths:
            raise ValueError("O inventário salvo do Drive está vazio.")
    elif inventory is not None:
        if os.environ.get("CIBIR_PROGRESS_DIR"):
            update_progress(output_dir, stage="drive_listing")
        photos = list_drive_photos(drive_link, IMAGE_EXTS, args.max_images)
        if not photos:
            raise ValueError("Nenhuma foto compatível foi encontrada. Confira se o link permite leitura sem login.")
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output_dir, delete=False) as temporary:
            pending_inventory = Path(temporary.name)
            try:
                json.dump(photos, temporary, ensure_ascii=False)
                temporary.close()
                pending_inventory.replace(inventory)
            finally:
                temporary.close()
                pending_inventory.unlink(missing_ok=True)
    checkpoints = [output_dir / stage / CHECKPOINT_FILE for stage in ("face", "global")]
    if not args.resume_drive:
        for checkpoint in checkpoints:
            checkpoint.unlink(missing_ok=True)
    commands = build_commands(
        python_executable=sys.executable,
        input_dir=input_dir or output_dir,
        output_dir=output_dir,
        device=args.device,
        det_size=args.det_size,
        batch_size=args.batch_size,
        workers=args.workers,
        max_images=args.max_images,
        drive_inventory=inventory,
    )
    for command in commands:
        print(f"[RUN] {subprocess.list2cmdline(command)}")
        subprocess.run(command, cwd=ROOT, check=True)

    if os.environ.get("CIBIR_PROGRESS_DIR"):
        update_progress(output_dir, stage="finalizing")
    face_manifest = output_dir / "face" / "face_index_manifest.json"
    global_manifest = output_dir / "global" / "global_index_manifest.json"
    manifest_path = write_run_manifest(
        output_dir / "collection_manifest.json",
        script_path=Path(__file__),
        method="photo_collection_preparation",
        configuration={
            "device": args.device,
            "det_size": args.det_size,
            "batch_size": args.batch_size,
            "workers": args.workers,
            "max_images": args.max_images,
            "identity_labels_stored": False,
            "collection_name": args.collection_name,
            **({"drive_link": drive_link} if drive_link else {}),
        },
        inputs={"input_directory": input_dir, **({"drive_inventory": inventory} if inventory else {})},
        result_files={
            "face_index_manifest": face_manifest,
            "global_index_manifest": global_manifest,
        },
        extra={
            "face_index_directory": str(output_dir / "face"),
            "global_index_directory": str(output_dir / "global"),
        },
    )
    if inventory is None and args.app_job:
        (output_dir / INVENTORY).unlink(missing_ok=True)
    print(f"[OK] Collection prepared: {output_dir}")
    print(f"[OK] Manifest: {manifest_path}")
    return 0


def main() -> int:
    args = parse_args()
    if os.environ.get("CIBIR_PROGRESS_DIR"):
        update_progress(args.output_dir.resolve(), state="running", stage="starting", pid=os.getpid())
    if not args.app_job:
        return prepare(args)
    from retrieval.adapters.album_store import INCOMPLETE_MARKER, REQUIRED_FILES

    output_dir = args.output_dir.resolve()
    if not os.environ.get("CIBIR_PROGRESS_DIR"):
        update_progress(output_dir, state="running", stage="starting", pid=os.getpid())
    try:
        if args.input_dir is None and args.drive_link is None:
            load_app_job(args)
        result = prepare(args)
        if result != 0 or not all((output_dir / path).is_file() for path in REQUIRED_FILES):
            raise RuntimeError("A preparação não gerou todos os índices necessários")
        update_progress(output_dir, stage="finalizing")
        (output_dir / INCOMPLETE_MARKER).unlink()
        update_progress(output_dir, state="completed", stage="completed")
        for stage in ("face", "global"):
            try:
                (output_dir / stage / CHECKPOINT_FILE).unlink(missing_ok=True)
            except OSError:
                print(f"[WARN] Não foi possível remover o ponto de retomada de {stage}.")
        return result
    except subprocess.CalledProcessError as exc:
        if exc.returncode == DRIVE_PAUSE_EXIT:
            update_progress(output_dir, state="paused")
            return DRIVE_PAUSE_EXIT
        update_progress(output_dir, state="failed", error="A preparação não terminou. Consulte os detalhes e tente novamente.")
        raise
    except BaseException as exc:
        message = str(exc) if isinstance(exc, ValueError) else "A preparação não terminou. Consulte os detalhes e tente novamente."
        update_progress(output_dir, state="failed", error=message)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
