"""Presentation-only components shared by the personal and research screens."""

from __future__ import annotations

import base64
from html import escape
import io
from pathlib import Path
from zipfile import ZipFile

import cv2
import pandas as pd
import streamlit as st
from PIL import Image

from retrieval.adapters.drive_photos import drive_photo_id, materialize_photo
from retrieval.adapters.image_preview import load_gallery_preview

ROOT = Path(__file__).resolve().parents[2]
RESULTS_PER_PAGE = 24
ZIP_PART_MAX_BYTES = 128 * 1024 * 1024
ZIP_ENTRY_OVERHEAD = 512
ZIP_TRAILER_OVERHEAD = 64


def apply_style() -> None:
    st.markdown("""
        <style>
        .block-container { max-width: 1240px; padding-top: 4rem; padding-bottom: 4rem; }
        h1 { letter-spacing: -.04em; font-size: 2.5rem; padding-bottom: .5rem; }
        h2, h3 { letter-spacing: -.025em; }
        [data-testid="stSidebar"] { border-right: 1px solid #DCE5E1; background: #FFFFFF; }
        [data-testid="stCaptionContainer"] { color: #4B5F58; }
        [data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px; }
        [data-testid="stVerticalBlockBorderWrapper"] > div { border-color: #DCE5E1; }
        .fotuni-eyebrow { color: #0F766E; font-size: .8rem; font-weight: 700;
            letter-spacing: .13em; margin: 0 0 .6rem; }
        button, input, [role="combobox"], [data-baseweb="select"] { min-height: 44px; }
        button:focus-visible, input:focus-visible, a:focus-visible,
        summary:focus-visible, [tabindex="0"]:focus-visible {
            outline: 3px solid #0F766E !important; outline-offset: 3px;
        }
        [data-testid="stRadio"] label { min-height: 44px; align-items: center; }
        [data-testid="stRadio"] label:has(input:focus-visible) {
            outline: 3px solid #0F766E; outline-offset: 3px;
        }
        .st-key-app_page [role="radiogroup"] { gap: .5rem; border-bottom: 1px solid #DCE5E1; padding-bottom: .6rem; }
        .st-key-app_page label { padding: .25rem .85rem; border-radius: .65rem; }
        .st-key-app_page label:has(input:checked) { background: #E0F0E9; color: #115E59; }
        .st-key-search_setup, .st-key-search_reference, .st-key-search_confirmation {
            background: #FFFFFF; border-radius: 16px;
        }
        .fotuni-photo { margin: 0; }
        .fotuni-photo img { display: block; width: 100%; max-height: 420px;
            object-fit: contain; border-radius: 12px; background: #EEF2EF; }
        .st-key-results_gallery .fotuni-photo img { height: 230px; }
        .fotuni-photo figcaption { color: #3E514A; font-size: .875rem;
            padding-top: .65rem; overflow-wrap: anywhere; }
        [data-testid="stDialog"] .fotuni-photo img { max-height: 65vh; }
        .st-key-results_gallery [data-testid="stVerticalBlockBorderWrapper"] { background: #FFFFFF; }
        @media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior: auto !important; } }
        @media (max-width: 850px) {
            .block-container { padding: 4rem 1rem 2rem; }
            h1 { font-size: 2rem; }
            [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
            [data-testid="stColumn"] {
                width: 100% !important; flex: 1 1 100% !important; min-width: 0 !important;
            }
            .st-key-app_page [role="radiogroup"] { flex-direction: row; flex-wrap: wrap; }
            .st-key-results_navigation [data-testid="stColumn"],
            .st-key-results_navigation_bottom [data-testid="stColumn"] {
                width: auto !important; flex: 1 1 28% !important;
            }
        }
        </style>
        """, unsafe_allow_html=True)


def show_user_error(message: str, error: Exception) -> None:
    st.error(message)
    with st.expander("Detalhes técnicos do erro"):
        st.code(f"{type(error).__name__}: {error}", language=None)


def show_photo(image, description: str, caption: str = "") -> None:
    """Bounded RGB preview with a real alternative text and escaped user filenames."""
    output = io.BytesIO()
    Image.fromarray(image).convert("RGB").save(output, format="JPEG", quality=85)
    encoded = base64.b64encode(output.getvalue()).decode("ascii")
    label = f"<figcaption>{escape(caption)}</figcaption>" if caption else ""
    st.markdown(f'<figure class="fotuni-photo"><img src="data:image/jpeg;base64,{encoded}" '
                f'alt="{escape(description, quote=True)}">{label}</figure>', unsafe_allow_html=True)


@st.dialog("Visualizar foto", width="large")
def show_photo_dialog(path: Path) -> None:
    try:
        show_photo(load_gallery_preview(path), f"Prévia de {path.name}", path.name)
        identifier = drive_photo_id(path)
        if identifier:
            st.link_button("Abrir original no Google Drive", f"https://drive.google.com/file/d/{identifier}/view")
        else:
            st.caption("Localização do original no computador")
            st.code(str(path), language=None)
    except (OSError, ValueError, cv2.error, RuntimeError) as exc:
        show_user_error("A foto não está disponível. Confira se a pasta original continua acessível.", exc)


def simplified_results(results: pd.DataFrame) -> pd.DataFrame:
    columns = {"Posição": results["rank"].astype(int),
               "Arquivo": results["image_path"].astype(str).map(lambda value: Path(value).name),
               "Similaridade": results["score"].astype(float).round(4)}
    if "face_score" in results:
        columns["Facial"] = results["face_score"].round(4)
    if "global_score" in results:
        columns["Global"] = results["global_score"].round(4)
    return pd.DataFrame(columns)


def result_photo_path(value: str) -> Path:
    return ROOT / Path(value)


def result_photos_zip(
    results: pd.DataFrame, *, start_index: int = 0, max_bytes: int = ZIP_PART_MAX_BYTES,
) -> tuple[io.BytesIO, int, int]:
    """Build one bounded ZIP part and return it, the next result index and item count."""
    if start_index < 0 or start_index >= len(results):
        raise ValueError("Não há mais fotos para incluir no ZIP.")
    if max_bytes <= ZIP_TRAILER_OVERHEAD + ZIP_ENTRY_OVERHEAD:
        raise ValueError("O limite da parte do ZIP é pequeno demais.")
    archive = io.BytesIO()
    included = 0
    used_bytes = ZIP_TRAILER_OVERHEAD
    with ZipFile(archive, mode="w") as photos:
        for row in results.iloc[start_index:].itertuples(index=False):
            path = result_photo_path(str(row.image_path))
            archive_name = f"{int(row.rank):04d}_{path.name}"
            overhead = ZIP_ENTRY_OVERHEAD + 2 * len(archive_name.encode("utf-8"))
            with materialize_photo(path) as local:
                size = local.stat().st_size
                if included and used_bytes + size + overhead > max_bytes:
                    break
                if used_bytes + size + overhead > max_bytes:
                    raise OSError(
                        f"A foto {path.name} excede o limite de {max_bytes // (1024 * 1024)} MiB por parte do ZIP."
                    )
                with local.open("rb") as source, photos.open(
                    archive_name, mode="w", force_zip64=True,
                ) as destination:
                    copied = 0
                    while chunk := source.read(256 * 1024):
                        copied += len(chunk)
                        if used_bytes + copied + overhead > max_bytes:
                            raise OSError(f"A foto {path.name} cresceu além do limite da parte do ZIP.")
                        destination.write(chunk)
                used_bytes += copied + overhead
                included += 1
    archive.seek(0)
    return archive, start_index + included, included


def show_gallery(results: pd.DataFrame, show_scores: bool = False) -> None:
    for position, row in enumerate(results.itertuples(index=False)):
        # A new row preserves ranking order in the DOM, on small screens and with a keyboard.
        if position % 3 == 0:
            columns = st.columns(3)
        with columns[position % 3], st.container(border=True):
            path = result_photo_path(str(row.image_path))
            try:
                show_photo(load_gallery_preview(path), f"Resultado {row.rank}: {path.name}", f"#{row.rank} · {path.name}")
            except (OSError, ValueError, cv2.error, RuntimeError):
                st.warning("Prévia indisponível. Confira se a foto original continua acessível.")
                st.caption(f"#{row.rank} · {path.name}")
            if st.button(f"Ampliar foto {row.rank}", key=f"preview_{row.rank}", help=f"Visualizar {path.name} e a localização do original", width="stretch"):
                show_photo_dialog(path)
            if show_scores:
                st.caption(f"Similaridade: {float(row.score):.4f}")


def change_results_page(delta: int, pages: int) -> None:
    st.session_state["results_page"] = max(1, min(pages, st.session_state.get("results_page", 1) + delta))


def show_results_zip(results: pd.DataFrame) -> None:
    signature = tuple((int(row.rank), str(row.image_path)) for row in results.itertuples(index=False))
    export = st.session_state.get("zip_export", {})
    if export.get("signature") != signature:
        export = {"signature": signature, "next_index": 0, "part": 0}
        st.session_state["zip_export"] = export
    if export["next_index"] < len(results):
        part = export["part"] + 1
        label = "Preparar ZIP das fotos encontradas" if part == 1 else f"Preparar próxima parte ({part})"
        if st.button(label, key="prepare_results_zip"):
            export.pop("archive", None)
            try:
                with st.spinner(f"Preparando a parte {part} do ZIP…"):
                    archive, next_index, count = result_photos_zip(results, start_index=export["next_index"])
            except (OSError, ValueError) as exc:
                show_user_error("Não foi possível preparar esta parte. Confira se as fotos originais continuam acessíveis.", exc)
            else:
                export.update(archive=archive, next_index=next_index, part=part, count=count)
    if "archive" not in export:
        return
    part = export["part"]
    st.download_button(
        f"Baixar parte {part} ({export['count']} fotos)",
        export["archive"],
        file_name=f"fotuni-fotos-encontradas-parte-{part:03}.zip",
        mime="application/zip", on_click="ignore", key=f"download_results_zip_{part}",
    )
    if export["next_index"] >= len(results):
        st.success("Todas as partes do ZIP foram preparadas.")
    else:
        st.caption("Cada parte tem até 128 MiB. Baixe esta parte antes de preparar a próxima.")


@st.fragment
def show_search_results(results: pd.DataFrame, show_technical: bool = False, elapsed: float | None = None,
                        *, facial: bool = True) -> None:
    st.divider()
    heading, count = st.columns([4, 1])
    heading.subheader("Fotos encontradas")
    count.metric("Resultados", len(results))
    st.caption("Confira as fotos: semelhança facial não comprova a identidade da pessoa." if facial else
               "Fotos ordenadas pela semelhança da imagem inteira: cores, formas e conteúdo visual.")
    if results.empty or not facial:
        st.session_state.pop("zip_export", None)
    if results.empty:
        st.info("Nenhuma foto passou pelos critérios desta busca. Tente outra referência ou reduza o rigor em Ajustes da busca." if facial else
                "Nenhuma foto foi encontrada. Tente outra referência ou confira se o álbum tem fotos disponíveis para busca visual.")
        return
    if facial:
        show_results_zip(results)
    pages = (len(results) + RESULTS_PER_PAGE - 1) // RESULTS_PER_PAGE
    if pages > 1:
        current = st.session_state.get("results_page", 1)
        if not 1 <= current <= pages:
            st.session_state["results_page"] = 1
        with st.container(key="results_navigation"):
            back, jump, forward = st.columns([1, 1, 1])
            current = st.session_state.get("results_page", 1)
            back.button("← Anterior", disabled=current <= 1, on_click=change_results_page, args=(-1, pages), width="stretch")
            with jump:
                page = int(st.number_input("Página dos resultados", min_value=1, max_value=pages, step=1,
                                           key="results_page", help=f"Digite uma página entre 1 e {pages}."))
            forward.button("Próxima →", disabled=current >= pages, on_click=change_results_page, args=(1, pages), width="stretch")
    else:
        page = 1
    first = (page - 1) * RESULTS_PER_PAGE
    visible = results.iloc[first:first + RESULTS_PER_PAGE]
    st.caption(f"Mostrando {first + 1}–{first + len(visible)} de {len(results)} resultados. Página {page} de {pages}.")
    with st.container(key="results_gallery"):
        show_gallery(visible, show_scores=show_technical)
    if pages > 1:
        with st.container(key="results_navigation_bottom"):
            back, status, forward = st.columns(3)
            back.button("Página anterior", disabled=page <= 1, on_click=change_results_page,
                        args=(-1, pages), width="stretch")
            status.caption(f"Página {page} de {pages} · {len(results)} resultados")
            forward.button("Próxima página", disabled=page >= pages, on_click=change_results_page,
                           args=(1, pages), width="stretch")
    if show_technical:
        with st.expander("Dados da busca e tabela técnica"):
            if elapsed is not None:
                st.caption(f"Tempo da chamada de busca: {elapsed:.3f} s. Não inclui análise facial prévia nem exibição das fotos.")
            st.dataframe(simplified_results(visible), width="stretch", hide_index=True)
            st.dataframe(visible, width="stretch", hide_index=True)
