from __future__ import annotations

import json
import sys
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from retrieval.adapters.drive_checkpoint import DriveCheckpoint
from retrieval.adapters.drive_photos import (
    DRIVE_PATH, INVENTORY, DriveDownloadPaused, list_drive_photos,
    materialize_photo, read_drive_inventory,
)


class DrivePhotosTests(unittest.TestCase):
    def test_sample_stops_discovery_once_the_limit_is_met(self):
        folder = "root-folder-id"
        html = """
            <a href="https://drive.google.com/drive/folders/sub-folder-id">
              <div class="flip-entry-title">Subpasta</div>
            </a>
            <a href="https://drive.google.com/file/d/movie-file-id/view">
              <div class="flip-entry-title">video.mp4</div>
            </a>
            <a href="https://drive.google.com/file/d/photo-file-id/view">
              <div class="flip-entry-title">Café &amp; família.JPG</div>
            </a>
        """
        with mock.patch("retrieval.adapters.drive_photos.requests.Session") as session:
            get = session.return_value.__enter__.return_value.get
            response = get.return_value.__enter__.return_value
            response.url = "https://drive.google.com/embeddedfolderview"
            response.content = html.encode("utf-8")
            paths = list_drive_photos(f"https://drive.google.com/drive/folders/{folder}", (".jpg",), 1)
        self.assertEqual(paths, [f"{DRIVE_PATH.name}/photo-file-id/Café & família.JPG"])
        get.assert_called_once()

    def test_temporary_original_is_removed_when_the_decoder_fails(self):
        remote = DRIVE_PATH / "photo-file-id" / "Foto.JPG"
        with mock.patch("retrieval.adapters.drive_photos.requests.get") as get:
            response = get.return_value.__enter__.return_value
            response.headers = {"Content-Disposition": "attachment"}
            response.iter_content.return_value = [b"photo bytes"]
            with self.assertRaisesRegex(ValueError, "decoding failed"):
                with materialize_photo(remote) as temporary:
                    self.assertEqual(temporary.suffix, ".JPG")
                    self.assertEqual(temporary.read_bytes(), b"photo bytes")
                    raise ValueError("decoding failed")
        self.assertFalse(temporary.parent.exists())

    def test_html_quota_response_pauses_preparation_even_with_http_200(self):
        with mock.patch("retrieval.adapters.drive_photos.requests.get") as get:
            response = get.return_value.__enter__.return_value
            response.status_code = 200
            response.headers = {"Content-Type": "text/html"}
            response.raw.read.return_value = b"<title>Google Drive - Quota exceeded</title>"
            with self.assertRaisesRegex(DriveDownloadPaused, "cota de download"):
                with materialize_photo(DRIVE_PATH / "photo-file-id" / "Foto.jpg"):
                    self.fail("A quota page must never reach the image decoder.")

    def test_inventory_only_reads_the_albums_own_file(self):
        with TemporaryDirectory() as folder:
            output = Path(folder)
            item = f"{DRIVE_PATH.name}/photo-file-id/Foto.JPG"
            raw = json.dumps([item]).encode()
            (output / INVENTORY).write_bytes(raw)
            self.assertEqual(read_drive_inventory(output), ([DRIVE_PATH / "photo-file-id" / "Foto.JPG"], raw))
            with self.assertRaisesRegex(ValueError, "próprio álbum"):
                read_drive_inventory(output, output / "another.json")
            (output / INVENTORY).write_text(json.dumps([f"{item}/../../Foto.JPG"]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "referência inválida"):
                read_drive_inventory(output)

    def test_restore_only_committed_batches_and_keep_metadata_aligned(self):
        with TemporaryDirectory() as folder:
            output = Path(folder)
            inventory = b"first inventory"
            checkpoint = DriveCheckpoint(output, inventory, settings=("face", "cpu"))
            rows = {"rows": []}
            vectors = []
            checkpoint.restore(rows, vectors)
            rows["rows"].append({"embedding_row": 0})
            vectors.append(np.array([1, 2]))
            checkpoint.save(32, rows, vectors, stats={"read_failures": 1})
            rows["rows"].append({"embedding_row": 1})
            vectors.append(np.array([3, 4]))

            resumed = DriveCheckpoint(output, inventory, settings=("face", "cpu"))
            restored_rows, restored_vectors = {"rows": []}, []
            stats = resumed.restore(restored_rows, restored_vectors)
            self.assertEqual(resumed.saved, 32)
            self.assertEqual(restored_rows["rows"], [{"embedding_row": 0}])
            np.testing.assert_array_equal(restored_vectors, [[1, 2]])
            self.assertEqual(stats, {"read_failures": 1})
