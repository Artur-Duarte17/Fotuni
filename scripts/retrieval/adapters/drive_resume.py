"""Launch a Drive resume using the installed worker code in a fresh process."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def resume_drive_album(output_dir: Path, *, device: str) -> None:
    scripts_dir = Path(__file__).resolve().parents[2]
    try:
        launcher = subprocess.run(
            [sys.executable, "-m", "retrieval.adapters.drive_resume",
             str(output_dir), "--device", device],
            cwd=scripts_dir, capture_output=True, encoding="utf-8", errors="replace",
            timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise OSError("A retomada não respondeu a tempo. Confira o status do álbum.") from exc
    if launcher.returncode:
        raise OSError(launcher.stderr.strip() or "A retomada não pôde ser iniciada.")


def main() -> int:
    from retrieval.adapters import album_store
    from retrieval.adapters.album_jobs import start_album_preparation

    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"), required=True)
    args = parser.parse_args()
    try:
        output = album_store._validate_output(args.output_dir, album_store.COLLECTIONS_DIR)
        pending = album_store._read_json(output / album_store.INCOMPLETE_MARKER)
        if not pending.get("drive_link") or not pending.get("name"):
            raise ValueError("A preparação pendente do Drive não foi encontrada.")
        start_album_preparation(None, output, pending["name"], device=args.device, overwrite=True,
                                drive_link=pending["drive_link"], max_images=pending.get("max_images"),
                                resume=True)
    except (OSError, ValueError, album_store.AlbumPreparationError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
