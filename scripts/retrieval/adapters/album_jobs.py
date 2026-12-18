"""Preparation jobs run independently of Streamlit pages and browser sessions."""

from __future__ import annotations

import ctypes
import json
import os
import shlex
import subprocess
import time
from pathlib import Path

from retrieval.adapters import album_store
from retrieval.adapters.drive_photos import folder_id
from retrieval.adapters.preparation_progress import LOG_FILE, read_progress, update_progress

_process_snapshot: tuple[float, list[list[str]]] = (0.0, [])
_children: dict[Path, subprocess.Popen] = {}


def _pid_alive(pid: int) -> bool:
    if os.name == "nt":
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel.OpenProcess(0x00100000, False, pid)
        if not handle:
            return ctypes.get_last_error() == 5  # Access denied is not proof of termination.
        try:
            return kernel.WaitForSingleObject(handle, 0) == 0x102
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _legacy_stage(output_dir: Path) -> str | None:
    """Read-only detection for jobs started before progress tracking existed."""
    global _process_snapshot
    now = time.monotonic()
    if now - _process_snapshot[0] > 3:
        commands = []
        if os.name == "nt":
            try:
                result = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                     "@(Get-CimInstance Win32_Process -Filter \"Name = 'python.exe'\" | "
                     "Select-Object -ExpandProperty CommandLine) | ConvertTo-Json -Compress"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=8,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                values = json.loads(result.stdout or "[]")
                for value in values if isinstance(values, list) else [values]:
                    if value and ("prepare_collection.py" in value or "01_index_" in value):
                        commands.append([part.strip('"') for part in shlex.split(value, posix=False)])
            except (OSError, ValueError, subprocess.SubprocessError):
                pass
        else:
            for path in Path("/proc").glob("[0-9]*/cmdline"):
                try:
                    commands.append(path.read_bytes().decode().strip("\0").split("\0"))
                except (OSError, UnicodeError):
                    continue
        _process_snapshot = (now, commands)
    stage = None
    for command in _process_snapshot[1]:
        if "--output-dir" not in command:
            continue
        try:
            target = Path(command[command.index("--output-dir") + 1]).resolve()
        except (IndexError, OSError):
            continue
        if target == output_dir.resolve() and any(Path(arg).name == "prepare_collection.py" for arg in command):
            stage = stage or "starting"
        elif target == (output_dir / "face").resolve() and any(Path(arg).name == "01_index_faces.py" for arg in command):
            stage = "face"
        elif target == (output_dir / "global").resolve() and any(Path(arg).name == "01_index_global_resnet.py" for arg in command):
            stage = "global"
    return stage


def preparation_status(output_dir: Path) -> dict:
    progress = read_progress(output_dir)
    child = _children.get(output_dir.resolve())
    if child is not None and child.poll() is not None:
        _children.pop(output_dir.resolve(), None)
        child = None
    if album_store.album_is_ready(output_dir):
        return {**progress, "state": "completed", "stage": "completed"}
    if not (output_dir / album_store.INCOMPLETE_MARKER).exists():
        return {}
    if not progress:
        stage = _legacy_stage(output_dir)
        return {"state": "running" if stage else "interrupted", "stage": stage, "legacy": True}
    if progress.get("state") in {"queued", "running"}:
        alive = child.poll() is None if child is not None else (
            _pid_alive(int(progress["pid"])) if progress.get("pid") else
            time.time() - progress.get("started_at", 0) < 30
        )
        if not alive:
            return {**progress, "state": "interrupted"}
    return progress


def any_preparation_running(collections_dir: Path = album_store.COLLECTIONS_DIR) -> bool:
    return any(preparation_status(album.output_dir).get("state") in {"queued", "running"}
               for album in album_store.discover_albums(collections_dir) if not album.ready)


def start_album_preparation(
    photo_dir: Path | None, output_dir: Path, name: str, *, device: str = "cpu", overwrite: bool = False,
    drive_link: str | None = None, max_images: int | None = None, resume: bool = False,
    collections_dir: Path = album_store.COLLECTIONS_DIR,
) -> None:
    if drive_link:
        folder_id(drive_link)
    if (photo_dir is None and not drive_link) or (photo_dir is not None and drive_link):
        raise ValueError("Informe uma pasta ou um link do Drive.")
    if max_images is not None and max_images <= 0:
        raise ValueError("O limite de fotos precisa ser positivo.")
    # The short lock covers validation and launch, never the page lifetime.
    if not album_store._PREPARATION_LOCK.acquire(blocking=False):
        raise ValueError("Outro álbum já está sendo preparado. Aguarde o término")
    try:
        if any_preparation_running(collections_dir):
            raise ValueError("Outro álbum já está sendo preparado. Aguarde o término")
        photo_dir, output_dir = album_store.validate_preparation(
            photo_dir, output_dir, name, device, overwrite, collections_dir)
        if resume:
            marker = album_store._read_json(output_dir / album_store.INCOMPLETE_MARKER)
            if not drive_link or marker.get("drive_link") != drive_link or marker.get("max_images") != max_images:
                raise ValueError("A preparação pendente do Drive não foi encontrada.")
            device = marker.get("device") or device
            if device not in {"cpu", "cuda"}:
                raise ValueError("Dispositivo inválido no estado salvo da preparação.")
        album_store.begin_preparation(photo_dir, output_dir, name, drive_link=drive_link,
                                      max_images=max_images, device=device)
        command = album_store.preparation_command(photo_dir, output_dir, name.strip(), device, overwrite,
                                                  drive_link=drive_link, max_images=max_images)
        command.append("--app-job")
        if resume:
            command.append("--resume-drive")
        try:
            with (output_dir / LOG_FILE).open("a" if resume else "w", encoding="utf-8") as log:
                _children[output_dir] = subprocess.Popen(
                    command, cwd=album_store.ROOT, stdout=log, stderr=subprocess.STDOUT,
                    shell=False,
                    env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8",
                         "CIBIR_PROGRESS_DIR": str(output_dir)},
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
        except OSError as exc:
            update_progress(output_dir, state="failed", error="Não foi possível iniciar a preparação")
            raise album_store.AlbumPreparationError("Não foi possível iniciar a preparação do álbum", str(exc)) from exc
    finally:
        album_store._PREPARATION_LOCK.release()
