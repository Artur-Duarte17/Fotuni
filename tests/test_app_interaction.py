"""Interaction regressions: task visibility, recovery, ordering and pagination."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from zipfile import ZipFile

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from retrieval.adapters.album_store import Album
from test_app_onboarding import SUMMARY, button, results_pagination_app


class InteractionTests(unittest.TestCase):
    def test_facial_export_prepares_all_pages_with_distinct_originals(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            paths = []
            for rank in range(1, 26):
                path = folder / str(rank) / "foto.jpg"
                path.parent.mkdir()
                path.write_bytes(f"original {rank}".encode())
                paths.append(str(path))

            def search_app():
                import pandas as pd
                import streamlit as st
                from app.components import show_search_results

                results = pd.DataFrame({"rank": range(1, 26), "image_path": st.session_state["paths"]})
                show_search_results(results)

            with mock.patch("app.components.show_gallery"), mock.patch("app.components.st.download_button") as download:
                app = AppTest.from_function(search_app)
                app.session_state["paths"] = paths
                app.run()
                download.assert_not_called()
                button(app, "Preparar ZIP das fotos encontradas").click().run()
                self.assertEqual(len(app.exception), 0)
                download.assert_called_once()
                with ZipFile(download.call_args.args[1]) as archive:
                    self.assertEqual(len(archive.namelist()), 25)
                    for rank in range(1, 26):
                        self.assertEqual(archive.read(f"{rank:04d}_foto.jpg"), f"original {rank}".encode())

    def test_facial_export_splits_originals_into_bounded_parts(self):
        from app.components import result_photos_zip

        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            rows = []
            for rank in range(1, 4):
                path = folder / f"{rank}.jpg"
                path.write_bytes(bytes([rank]) * 1000)
                rows.append({"rank": rank, "image_path": str(path)})
            results = pd.DataFrame(rows)
            next_index = 0
            parts = []
            while next_index < len(results):
                archive, next_index, count = result_photos_zip(results, start_index=next_index, max_bytes=1600)
                parts.append((archive, count))
            self.assertEqual([count for _, count in parts], [1, 1, 1])
            for number, (archive_data, _) in enumerate(parts, start=1):
                self.assertLessEqual(len(archive_data.getbuffer()), 1600)
                with ZipFile(archive_data) as archive:
                    self.assertEqual(archive.namelist(), [f"{number:04d}_{number}.jpg"])
                    self.assertEqual(len(archive.read(archive.namelist()[0])), 1000)

    def test_completed_album_monitor_and_search_have_independent_manage_buttons(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            album = Album("Semana Santa", folder / "indexes", folder, True)
            for context in ("monitor", "search"):
                with self.subTest(context=context), mock.patch(
                    "retrieval.adapters.album_store.discover_albums", return_value=[album]
                ), mock.patch("retrieval.adapters.album_store.album_summary", return_value=SUMMARY), mock.patch(
                    "app.album_views.preparation_status", return_value={"state": "completed"}
                ), mock.patch("app.album_views.start_album_preparation") as prepare:
                    app = AppTest.from_file(str(ROOT / "scripts/app/streamlit_app.py"))
                    app.session_state["tracked_preparation"] = str(album.output_dir)
                    app.session_state["album_selection"] = str(album.output_dir)
                    app.run()
                    self.assertEqual(len(app.exception), 0)
                    manage = [item for item in app.button if item.label == "Gerenciar álbum"]
                    self.assertEqual(len(manage), 2)
                    self.assertEqual(len({item.key for item in manage}), 2)
                    next(item for item in manage if item.key == f"summary_manage_{context}_{album.output_dir}").click().run()
                    self.assertEqual(len(app.exception), 0)
                    self.assertEqual(app.radio(key="app_page").value, "Meus álbuns")
                    self.assertEqual(app.radio(key="album_action").value, "Álbuns cadastrados")
                    self.assertEqual(app.session_state["album_edit_selection"], str(album.output_dir))
                    prepare.assert_not_called()

    def test_navigation_and_search_choices_are_visible_in_main_content(self):
        with tempfile.TemporaryDirectory() as temporary:
            album = Album("Viagem", Path(temporary) / "indexes", Path(temporary), True)
            with mock.patch("retrieval.adapters.album_store.discover_albums", return_value=[album]), mock.patch(
                "retrieval.adapters.album_store.album_summary", return_value=SUMMARY
            ):
                app = AppTest.from_file(str(ROOT / "scripts/app/streamlit_app.py")).run()
        self.assertEqual(len(app.exception), 0)
        self.assertIn("app_page", [item.key for item in app.main.radio])
        self.assertEqual({"album_selection", "search_mode_Uso pessoal"},
                         {item.key for item in app.main.selectbox})
        self.assertNotIn("album_selection", [item.key for item in app.sidebar.selectbox])

    def test_invalid_album_fields_are_reported_before_starting_worker(self):
        with mock.patch("retrieval.adapters.album_store.discover_albums", return_value=[]), mock.patch(
            "app.album_views.start_album_preparation"
        ) as start:
            app = AppTest.from_file(str(ROOT / "scripts/app/streamlit_app.py")).run()
            button(app, "Preparar meu primeiro álbum").click().run()
            button(app, "Preparar álbum").click().run()
            self.assertEqual(len(app.error), 2)
            self.assertIn("Dê um nome", app.error[0].value)
            self.assertIn("Informe a pasta", app.error[1].value)
            start.assert_not_called()
            button(app, "Voltar aos álbuns").click().run()
            self.assertEqual(app.radio(key="album_action").value, "Álbuns cadastrados")

    def test_previous_next_and_jump_keep_bounds_and_ranking_order(self):
        with mock.patch("app.components.load_gallery_preview", return_value=np.zeros((4, 4, 3), dtype=np.uint8)):
            app = AppTest.from_function(results_pagination_app).run()
            self.assertTrue(button(app, "← Anterior").disabled)
            button(app, "Próxima →").click().run()
            self.assertEqual(app.number_input(key="results_page").value, 2)
            self.assertTrue(any("25–48 de 61" in item.value for item in app.caption))
            button(app, "Próxima →").click().run()
            self.assertTrue(button(app, "Próxima →").disabled)
            button(app, "← Anterior").click().run()
            self.assertEqual(app.number_input(key="results_page").value, 2)
            html = "\n".join(item.value for item in app.markdown)
            positions = [html.index(f"Resultado {rank}:") for rank in range(25, 49)]
            self.assertEqual(positions, sorted(positions))
            button(app, "Próxima página").click().run()
            self.assertEqual(app.number_input(key="results_page").value, 3)
            self.assertTrue(button(app, "Próxima página").disabled)
            button(app, "Página anterior").click().run()
            self.assertEqual(app.number_input(key="results_page").value, 2)

    def test_photo_dialog_shows_preview_and_original_location(self):
        with mock.patch("app.components.load_gallery_preview", return_value=np.zeros((4, 4, 3), dtype=np.uint8)):
            app = AppTest.from_function(results_pagination_app).run()
            button(app, "Ampliar foto 1").click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertIn("photo_1.jpg", app.code[0].value)

    def test_filename_is_escaped_in_image_caption_and_alternative_text(self):
        def gallery_app():
            from app.components import show_gallery
            import pandas as pd
            show_gallery(pd.DataFrame({"rank": [1], "score": [0.9],
                                       "image_path": ['foto_<img onerror="alert(1)">.jpg']}))

        with mock.patch("app.components.load_gallery_preview", return_value=np.zeros((4, 4, 3), dtype=np.uint8)):
            app = AppTest.from_function(gallery_app).run()
        html = "\n".join(item.value for item in app.markdown)
        self.assertIn("alt=", html)
        self.assertNotIn('<img onerror=', html)
        self.assertIn("&lt;img onerror=&quot;", html)

    def test_missing_face_offers_visual_search_without_running_a_search_automatically(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            album = Album("Viagem", folder / "indexes", folder, True)
            upload = mock.Mock()
            upload.name = "paisagem.jpg"
            with mock.patch("retrieval.adapters.album_store.discover_albums", return_value=[album]), mock.patch(
                "retrieval.adapters.album_store.album_summary", return_value=SUMMARY
            ), mock.patch("streamlit.file_uploader", return_value=upload), mock.patch(
                "app.runtime.save_upload", return_value=folder / "reference.jpg"
            ), mock.patch("retrieval.adapters.image_preview.load_gallery_preview", return_value=np.zeros((4, 4, 3), dtype=np.uint8)), mock.patch(
                "app.runtime.cached_reference_faces", return_value=(np.zeros((4, 4, 3), dtype=np.uint8), [])
            ), mock.patch("app.runtime.execute_search") as search:
                app = AppTest.from_file(str(ROOT / "scripts/app/streamlit_app.py")).run()
                button(app, "Procurar fotos parecidas").click().run()
                self.assertEqual(app.selectbox(key="search_mode_Uso pessoal").value, "Buscar imagem semelhante")
                self.assertFalse(button(app, "Buscar fotos no álbum").disabled)
                self.assertEqual(len(app.exception), 0)
                search.assert_not_called()


if __name__ == "__main__":
    unittest.main()
