from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from retrieval.adapters import album_jobs, album_store
from retrieval.adapters.preparation_progress import IndexProgress, LOG_FILE, read_progress, update_progress


class AlbumJobTests(unittest.TestCase):
    def test_start_returns_without_waiting_and_registers_album_before_launch(self):
        with tempfile.TemporaryDirectory() as temporary:
            task = Path(temporary)
            photos = task / "photos"
            photos.mkdir()
            collections = task / "collections"
            output = collections / "familia"

            def launch(command, **kwargs):
                self.assertEqual(command, [sys.executable, str(ROOT / "scripts" / "prepare_collection.py"), "--app-job"])
                self.assertTrue((output / album_store.INCOMPLETE_MARKER).exists())
                self.assertEqual(read_progress(output)["state"], "queued")
                self.assertEqual(kwargs["env"]["CIBIR_PROGRESS_DIR"], str(output))
                return mock.Mock(poll=mock.Mock(return_value=None))

            with mock.patch.dict(album_jobs._children, clear=True), mock.patch(
                "retrieval.adapters.album_jobs.subprocess.Popen", side_effect=launch
            ) as process:
                album_jobs.start_album_preparation(photos, output, "Família", collections_dir=collections)
                self.assertFalse(album_store.discover_albums(collections)[0].ready)
                self.assertEqual(album_jobs.preparation_status(output)["state"], "queued")
                with self.assertRaisesRegex(ValueError, "Outro álbum"):
                    album_jobs.start_album_preparation(photos, collections / "outro", "Outro", collections_dir=collections)
                with self.assertRaisesRegex(ValueError, "sendo preparado"):
                    album_store.remove_album(output, confirmed=True, collections_dir=collections)
                self.assertEqual(process.call_count, 1)

    def test_progress_is_recovered_without_browser_session_or_process_registry(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            album_store.begin_preparation(output / "photos", output, "Família")
            update_progress(output, state="running", pid=os.getpid(), stage="face", face_completed=4, face_total=10)
            with mock.patch.dict(album_jobs._children, clear=True):
                status = album_jobs.preparation_status(output)
                self.assertEqual(status["state"], "running")
                self.assertEqual((status["face_completed"], status["face_total"]), (4, 10))
                with mock.patch("retrieval.adapters.album_jobs._pid_alive", return_value=False):
                    self.assertEqual(album_jobs.preparation_status(output)["state"], "interrupted")
            self.assertFalse(album_store.album_is_ready(output))

    def test_legacy_job_with_spaces_in_path_is_running_without_invented_counts(self):
        with tempfile.TemporaryDirectory(prefix="album with spaces ") as temporary:
            output = Path(temporary)
            (output / album_store.INCOMPLETE_MARKER).write_text("{}")
            commands = [
                [sys.executable, str(ROOT / "scripts/prepare_collection.py"), "--output-dir", str(output)],
                [sys.executable, str(ROOT / "scripts/face/01_index_faces.py"), "--output-dir", str(output / "face")],
            ]
            with mock.patch.object(album_jobs, "_process_snapshot", (time.monotonic(), commands)):
                status = album_jobs.preparation_status(output)
                self.assertEqual(status["state"], "running")
                self.assertEqual(status["stage"], "face")
                self.assertTrue(status["legacy"])
                self.assertNotIn("face_completed", status)

    def test_update_clears_previous_counts(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            update_progress(output, state="completed", face_completed=100, global_completed=100)
            album_store.begin_preparation(output / "photos", output, "Família")
            progress = read_progress(output)
            self.assertEqual(progress["state"], "queued")
            self.assertNotIn("face_completed", progress)
            self.assertNotIn("global_completed", progress)

    def test_face_progress_counts_skips_and_preserves_previous_stage(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            update_progress(output, state="running", pid=os.getpid())
            with mock.patch.dict(os.environ, {"CIBIR_PROGRESS_DIR": str(output)}):
                progress = IndexProgress("face", 3)
                self.assertEqual(read_progress(output)["stage"], "face_loading")
                for _ in progress.track(["valid", "no face", "unreadable"]):
                    continue
                snapshot = read_progress(output)
                self.assertEqual(snapshot["face_completed"], 3)
                global_progress = IndexProgress("global", 3)
                global_progress.update(3)
            snapshot = read_progress(output)
            self.assertEqual(snapshot["stage"], "global")
            self.assertEqual(snapshot["face_completed"], 3)
            self.assertEqual(snapshot["global_completed"], 3)
            self.assertEqual(snapshot["pid"], os.getpid())

    def test_launch_failure_is_visible_and_retriable(self):
        with tempfile.TemporaryDirectory() as temporary:
            task = Path(temporary)
            photos = task / "photos"
            photos.mkdir()
            output = task / "collections/familia"
            with mock.patch("retrieval.adapters.album_jobs.subprocess.Popen", side_effect=OSError("launch failed")):
                with self.assertRaises(album_store.AlbumPreparationError):
                    album_jobs.start_album_preparation(photos, output, "Família", collections_dir=output.parent)
            self.assertEqual(album_jobs.preparation_status(output)["state"], "failed")
            self.assertFalse(album_store.album_is_ready(output))

    def test_worker_success_removes_marker_only_after_all_outputs_exist(self):
        spec = importlib.util.spec_from_file_location("collection_job_test", ROOT / "scripts/prepare_collection.py")
        worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(worker)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            album_store.begin_preparation(output / "photos", output, "--overwrite", device="cuda")
            args = argparse.Namespace(app_job=True, output_dir=output, input_dir=None, drive_link=None)

            def prepare(job):
                self.assertTrue((output / album_store.INCOMPLETE_MARKER).exists())
                self.assertEqual(job.collection_name, "--overwrite")
                self.assertEqual(job.input_dir, output / "photos")
                self.assertEqual(job.device, "cuda")
                for name in album_store.REQUIRED_FILES:
                    path = output / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("{}")
                return 0

            with mock.patch.object(worker, "parse_args", return_value=args), mock.patch.object(worker, "prepare", side_effect=prepare):
                self.assertEqual(worker.main(), 0)
            self.assertTrue(album_store.album_is_ready(output))
            self.assertEqual(album_jobs.preparation_status(output)["state"], "completed")

    def test_real_worker_reports_failure_for_empty_folder_without_loading_models(self):
        # Real subprocess/CLI/file lifecycle, with no photographs or model inference.
        with tempfile.TemporaryDirectory() as temporary:
            task = Path(temporary)
            photos = task / "photos"
            photos.mkdir()
            output = task / "collections/empty"
            with mock.patch.dict(album_jobs._children, clear=True):
                album_jobs.start_album_preparation(photos, output, "Empty", collections_dir=output.parent)
                process = album_jobs._children[output.resolve()]
                self.assertNotEqual(process.wait(timeout=40), 0)
                self.assertEqual(album_jobs.preparation_status(output)["state"], "failed")
            self.assertIn("No images found", (output / LOG_FILE).read_text(encoding="utf-8"))
            self.assertFalse(album_store.album_is_ready(output))


if __name__ == "__main__":
    unittest.main()
