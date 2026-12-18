from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from app.album_views import show_album_preparation_summary, show_albums_page, show_preparation_monitor
from app.components import apply_style, show_photo, show_search_results, show_user_error
from app.runtime import (
    FACE_MODE, FUSION_MODE, GLOBAL_MODE, PERSONAL_PROFILE, RESEARCH_PROFILE,
    SearchSettings, cached_reference_faces, execute_search, open_album_action,
    save_upload, search_context,
)
from retrieval.adapters.album_store import Album, album_summary, discover_albums
from retrieval.adapters.image_preview import load_gallery_preview
from retrieval.domain.face_policy import bbox_string

PAGES = ["Buscar fotos", "Meus álbuns"]
RESEARCH_SOURCES = ["Meu álbum", "Índices personalizados"]


def manual_index_path(value: str) -> Path:
    path = Path(value.strip().strip('"'))
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


def initialize_session(albums: list[Album]) -> None:
    preparing = st.session_state.pop("pending_preparation", None)
    if preparing is not None:
        st.session_state["album_edit_selection"] = preparing
    ready = {str(album.output_dir): album for album in albums if album.ready}
    pending = st.session_state.pop("pending_album", None)
    if pending in ready:
        st.session_state["album_selection"] = pending
        st.session_state["app_page"] = "Buscar fotos"
    if st.session_state.pop("album_removed", False):
        st.session_state["app_page"] = "Meus álbuns"
        st.session_state["album_action"] = "Álbuns cadastrados" if albums else "Preparar / atualizar"
    if st.session_state.get("album_selection") not in ready:
        st.session_state.pop("album_selection", None)
    if st.session_state.get("app_page") not in PAGES:
        st.session_state["app_page"] = "Buscar fotos"
    if st.session_state.get("ui_profile") not in {PERSONAL_PROFILE, RESEARCH_PROFILE}:
        st.session_state["ui_profile"] = PERSONAL_PROFILE


def show_sidebar() -> tuple[str, str]:
    with st.sidebar:
        st.markdown("## Fotuni")
        st.caption("momentos únicos, fáceis de encontrar.")
        st.divider()
        with st.expander("Preferências"):
            profile = st.radio("Perfil de uso", [PERSONAL_PROFILE, RESEARCH_PROFILE], key="ui_profile",
                           help="Uso pessoal trabalha com seus álbuns. Pesquisa libera acervos e parâmetros experimentais.")
            device = st.selectbox("Processamento", ["cpu", "cuda"], key="ui_device",
                                  format_func=lambda item: "CPU · padrão" if item == "cpu" else "GPU · requer CUDA configurada")
            st.caption("Vale para preparar álbuns e buscar fotos. Se houver erro na GPU, selecione CPU.")
        with st.expander("Como usar o Fotuni"):
            st.markdown("**1. Prepare um álbum** em Meus álbuns, usando uma pasta deste computador.\n\n"
                        "**2. Escolha como buscar** e envie uma foto de referência.\n\n"
                        "**3. Confira os resultados.** Use Ampliar foto para ver a prévia e a localização do original.")
            st.caption("Adicionou ou moveu fotos? Atualize o álbum em Meus álbuns. A preparação não precisa ser repetida a cada busca.")
        st.divider()
        st.caption("Processamento local · suas fotos continuam no computador.")
    return profile, device


def show_search_controls(albums: list[Album], profile: str, device: str) -> tuple[SearchSettings | None, Album | None, bool]:
    ready = {str(album.output_dir): album for album in albums if album.ready}
    album = None
    settings = None
    with st.container(border=True, key="search_setup"):
        st.subheader("1. Defina a busca")
        source = "Meu álbum"
        if profile == RESEARCH_PROFILE:
            if st.session_state.get("research_source") not in RESEARCH_SOURCES:
                st.session_state["research_source"] = RESEARCH_SOURCES[0]
            source = st.selectbox("Fonte das fotos", RESEARCH_SOURCES, key="research_source",
                                  help="Escolha de onde vêm as fotos. Em Meu álbum, selecione abaixo qual álbum usar.")
        choice, kind = st.columns([1, 1])
        with choice:
            if source == "Meu álbum":
                if ready:
                    key = st.selectbox("Álbum", list(ready), key="album_selection", format_func=lambda item: ready[item].name)
                    album = ready[key]
                    settings = SearchSettings(profile, album.name, album.face_index, album.global_index)
                    summary = album_summary(album)
                    count = summary.get("images_indexed")
                    st.caption(f"{count} fotos na busca visual · originais preservados" if count is not None else "Originais preservados na pasta do álbum")
                else:
                    st.info("Nenhum álbum pronto. Prepare sua pasta de fotos para começar.")
            else:
                face = st.text_input("Diretório do índice facial", key="research_face_path", placeholder="Caminho do índice face")
                global_dir = st.text_input("Diretório do índice global", key="research_global_path", placeholder="Caminho do índice global")
                settings = SearchSettings(profile, source, manual_index_path(face) if face.strip() else ROOT,
                                          manual_index_path(global_dir) if global_dir.strip() else ROOT) if face.strip() or global_dir.strip() else None
        with kind:
            modes = [FACE_MODE, GLOBAL_MODE] + ([FUSION_MODE] if profile == RESEARCH_PROFILE else [])
            mode = st.selectbox("Tipo de busca", modes, key=f"search_mode_{profile}",
                                format_func=lambda item: {FACE_MODE: "Encontrar uma pessoa", GLOBAL_MODE: "Encontrar fotos parecidas", FUSION_MODE: "Fusão facial + global · experimental"}[item])
            st.caption({FACE_MODE: "Encontre a mesma pessoa em outras fotos do álbum.",
                        GLOBAL_MODE: "Compare a imagem inteira: cores, formas e conteúdo visual.",
                        FUSION_MODE: "Combine rosto e imagem inteira para exploração experimental."}[mode])
        topk = None
        threshold = 0.35
        face_weight = 0.7
        with st.expander("Parâmetros de pesquisa" if profile == RESEARCH_PROFILE else "Ajustes da busca"):
            all_results = st.checkbox("Mostrar todos os resultados", value=True, key=f"all_results_{profile}")
            if not all_results:
                topk = int(st.number_input("Máximo de resultados", min_value=1, value=10, step=1, key=f"result_limit_{profile}"))
            if mode != GLOBAL_MODE:
                threshold = st.slider("Rigor da busca facial", -1.0, 1.0, -1.0 if profile == RESEARCH_PROFILE else 0.35, 0.01, key=f"threshold_{profile}")
                st.caption("Um valor maior exige mais semelhança, mas pode omitir fotos corretas. Não é uma porcentagem de certeza.")
            if mode == FUSION_MODE:
                face_weight = st.slider("Peso facial na fusão", 0.0, 1.0, 0.7, 0.05, key="research_face_weight")
                st.caption(f"Peso global: {1.0 - face_weight:.2f}. A fusão não tem superioridade garantida.")
            show_technical = st.checkbox("Mostrar dados técnicos", value=profile == RESEARCH_PROFILE, key=f"show_technical_{profile}")
    if settings is not None:
        settings = SearchSettings(profile, settings.source_name, settings.face_index, settings.global_index,
                                  mode, device, threshold, topk, face_weight)
    return settings, album, show_technical


def select_visual_search(profile: str) -> None:
    st.session_state[f"search_mode_{profile}"] = GLOBAL_MODE


def show_empty_search() -> None:
    with st.container(border=True):
        st.subheader("Suas fotos, prontas para reencontrar")
        st.write("Comece com uma pasta de fotografias deste computador. Prepare uma vez e volte sempre que quiser buscar.")
        steps = st.columns(3)
        steps[0].markdown("**Prepare seu álbum**\n\nDê um nome e informe uma pasta local ou um link do Google Drive.")
        steps[1].markdown("**Escolha uma referência**\n\nEnvie uma foto da pessoa ou da imagem que procura.")
        steps[2].markdown("**Reencontre o momento**\n\nConfira as fotos e abra uma prévia maior.")
        st.button("Preparar meu primeiro álbum", type="primary", on_click=open_album_action, args=("Preparar / atualizar",))


def show_search_page(albums: list[Album], profile: str, device: str) -> None:
    settings, album, show_technical = show_search_controls(albums, profile, device)
    if settings is None:
        if profile == PERSONAL_PROFILE:
            states = st.session_state.get("preparation_states", {})
            if any(state in {"queued", "running"} for state in states.values()):
                st.info("Seu álbum está sendo preparado. Acompanhe o progresso acima; as buscas serão liberadas ao concluir.")
            elif states:
                st.info("Nenhum álbum está pronto para buscar. Confira o estado acima ou abra Meus álbuns para preparar novamente.")
                st.button("Ir para Meus álbuns", on_click=open_album_action, args=("Álbuns cadastrados",))
            else:
                show_empty_search()
        else:
            st.info("Escolha um álbum pronto ou informe os índices de pesquisa. Não há um acervo científico selecionado automaticamente.")
        return
    if album is not None:
        if album.photo_dir is not None and not album.photo_dir.is_dir():
            st.warning("A pasta original não foi encontrada. Atualize o álbum para informar onde estão as fotos.")
            st.button("Atualizar endereço do álbum", on_click=open_album_action, args=("Preparar / atualizar", str(album.output_dir)))
            return
        show_album_preparation_summary(album, key_prefix="search")
    if settings.profile == RESEARCH_PROFILE:
        st.info("Modo pesquisa · exploração interativa. Esta tela não executa nem substitui os protocolos científicos de avaliação.")
        if settings.mode == FUSION_MODE:
            st.caption("A fusão combina identidade facial e conteúdo da imagem inteira; não se presume que melhore a recuperação.")
        with st.expander("Acervo e configuração usados nesta busca"):
            st.json({"acervo": settings.source_name, "modo": settings.mode, "processamento": settings.device,
                     "limite_resultados": settings.topk, "threshold_facial": settings.threshold if settings.mode != GLOBAL_MODE else None,
                     "peso_facial": settings.face_weight if settings.mode == FUSION_MODE else None,
                     "indice_facial": str(settings.face_index) if settings.mode != GLOBAL_MODE else None,
                     "indice_global": str(settings.global_index) if settings.mode != FACE_MODE else None,
                     "modelo_facial": "InsightFace · buffalo_l pré-treinado" if settings.mode != GLOBAL_MODE else None,
                     "modelo_global": "ResNet50 · ImageNet" if settings.mode != FACE_MODE else None})
    reference, selection = st.columns([1, 1])
    with reference, st.container(border=True, key="search_reference"):
        st.subheader("2. Foto de referência")
        uploaded = st.file_uploader("Escolha uma foto", type=["jpg", "jpeg", "png", "bmp", "webp", "heic", "heif"], key="reference_upload",
                                    help="JPG, PNG, BMP, WebP e fotos do iPhone em HEIC/HEIF são aceitos.")
        st.caption("A referência fica em uma cópia local de trabalho. O original é preservado.")
        query_path = None
        if uploaded is not None:
            try:
                query_path = save_upload(uploaded)
                show_photo(load_gallery_preview(query_path, max_side=720), f"Foto de referência: {uploaded.name}", uploaded.name)
            except (OSError, ValueError, cv2.error, RuntimeError) as exc:
                show_user_error("Não foi possível abrir esta foto. Verifique se o arquivo abre normalmente no computador ou escolha outra imagem.", exc)
                return
    face = None
    face_number = None
    with selection, st.container(border=True, key="search_confirmation"):
        st.subheader("3. Confirmar a busca")
        if query_path is None:
            st.info("Escolha a foto de referência para continuar.")
            st.caption("Para buscar uma pessoa, prefira uma foto nítida em que o rosto esteja visível.")
        elif settings.mode == GLOBAL_MODE:
            st.write("Vamos procurar fotos parecidas com a sua referência.")
            st.caption("Este modo usa a imagem inteira. Ele não identifica uma pessoa.")
        else:
            try:
                with st.spinner("Identificando os rostos da referência…"):
                    preview, faces = cached_reference_faces(str(query_path), settings.device)
            except Exception as exc:
                show_user_error("Não foi possível analisar os rostos desta foto. Tente outra imagem ou selecione CPU em Preferências.", exc)
                return
            if not faces:
                st.warning("Não encontramos um rosto nesta foto. Escolha outra referência mais nítida ou procure fotos parecidas com a imagem inteira.")
                st.button("Procurar fotos parecidas", on_click=select_visual_search, args=(profile,))
                return
            show_photo(preview, f"Referência com {len(faces)} rostos numerados", "Escolha abaixo o número da pessoa que procura.")
            face_number = st.selectbox("Pessoa que deve ser procurada", range(len(faces)),
                                        format_func=lambda number: f"Pessoa {number + 1}",
                                        key=f"reference_face_{query_path.stem}_{settings.device}", disabled=len(faces) == 1)
            if len(faces) == 1:
                st.caption("Um rosto encontrado e selecionado. Tudo pronto para buscar.")
            face = faces[int(face_number)]
            if face.vector is None:
                st.warning("Esse rosto não pôde ser usado na busca. Escolha outro ou envie outra foto.")
                return
            if show_technical:
                st.caption(f"Caixa facial selecionada: {bbox_string(face)}")
        st.caption(f"Buscar em: {settings.source_name}")
        clicked = st.button("Buscar fotos no álbum", type="primary", disabled=query_path is None, use_container_width=True)
    if query_path is None:
        return
    context = search_context(settings, query_path, face_number)
    if clicked:
        try:
            with st.spinner(f"Buscando em {settings.source_name}…"):
                started = time.perf_counter()
                results = execute_search(settings, query_path, face)
                elapsed = time.perf_counter() - started
        except Exception as exc:
            show_user_error("Não foi possível concluir a busca. Confira se a pasta original das fotos está disponível e tente novamente.", exc)
            return
        st.session_state["last_search"] = {"context": context, "results": results, "elapsed": elapsed}
        st.session_state["results_page"] = 1
    previous = st.session_state.get("last_search")
    if previous is not None and previous["context"] == context:
        show_search_results(previous["results"], show_technical, previous["elapsed"], facial=settings.mode != GLOBAL_MODE)
    elif previous is not None:
        st.info("A referência ou as opções da busca mudaram. Clique em Buscar fotos no álbum para ver os novos resultados.")


def main() -> None:
    st.set_page_config(page_title="Fotuni · Álbuns e pesquisa", page_icon="📷", layout="wide", initial_sidebar_state="auto")
    apply_style()
    albums = discover_albums()
    initialize_session(albums)
    profile, device = show_sidebar()
    st.markdown('<p class="fotuni-eyebrow">FOTUNI · SEUS MOMENTOS</p>', unsafe_allow_html=True)
    page = st.radio("Navegação", PAGES, key="app_page", horizontal=True, label_visibility="collapsed")
    st.title(page)
    st.caption("Reencontre uma pessoa ou uma imagem parecida nas suas fotografias." if page == "Buscar fotos" else
               "Prepare e gerencie suas pastas de fotos. Os originais continuam onde estão.")
    show_preparation_monitor(device)
    notice = st.session_state.pop("app_notice", None)
    if notice:
        st.success(notice)
    if page == "Meus álbuns":
        show_albums_page(albums, device)
    else:
        show_search_page(albums, profile, device)


if __name__ == "__main__":
    main()
