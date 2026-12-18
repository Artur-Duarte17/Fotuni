"""Album management screens; filesystem operations belong to the adapter."""

from __future__ import annotations

from pathlib import Path
import time

import streamlit as st

from app.runtime import clear_album_caches, open_album_action, use_album
from app.components import show_user_error
from retrieval.adapters import album_store
from retrieval.adapters.album_store import Album, AlbumPreparationError
from retrieval.adapters.album_jobs import any_preparation_running, preparation_status, start_album_preparation
from retrieval.adapters.drive_resume import resume_drive_album
from retrieval.adapters.preparation_progress import LOG_FILE

ALBUM_ACTIONS = ["Álbuns cadastrados", "Preparar / atualizar", "Remover"]


def album_drive_source(album: Album | None) -> tuple[str | None, int | None]:
    if album is None:
        return None, None
    try:
        return album.drive_link, album.max_images
    except AttributeError:
        # Streamlit can reload this screen while an older album adapter is still in memory.
        pending = album_store._read_json(album.output_dir / album_store.INCOMPLETE_MARKER)
        manifest = album_store._read_json(album.output_dir / "collection_manifest.json")
        source = pending or manifest.get("configuration", {})
        return source.get("drive_link"), source.get("max_images")


def show_album_preparation_summary(album: Album, *, key_prefix: str) -> None:
    summary = album_store.album_summary(album)
    face_failures = int(summary.get("face_read_failures") or 0)
    global_failures = int(summary.get("global_failures") or 0)
    has_failures = bool(face_failures or global_failures)
    if has_failures:
        st.warning("Há arquivos fora da busca por falha de leitura. Abra o resumo abaixo para conferir quais são.")
    with st.expander("Resumo da preparação · fotos disponíveis e avisos"):
        counters = st.columns(3)
        for column, label, key in zip(counters,
                ("Arquivos analisados", "Fotos na busca visual", "Fotos com rosto"),
                ("images_scanned", "images_indexed", "images_with_faces")):
            value = summary.get(key)
            column.metric(label, value if value is not None else "Não informado")
        without_face = summary.get("images_without_faces")
        if without_face is not None:
            st.caption(f"Fotos sem rosto detectado: {without_face}. Elas ainda podem participar da busca visual.")
        st.caption("Uma foto com vários rostos é contada uma vez em Fotos com rosto. Arquivos analisados incluem tentativas de leitura que falharam.")
        if has_failures:
            st.write(f"Falhas de leitura na análise facial: {face_failures}. Na análise visual: {global_failures}.")
            st.caption("Um mesmo arquivo pode falhar nas duas etapas; essas contagens não devem ser somadas como arquivos distintos.")
            failures = album_store.album_read_failures(album)
            if failures:
                st.write("Arquivos com falha na análise visual:")
                for failure in failures:
                    st.text(failure["filename"])
                if global_failures > len(failures):
                    st.caption(f"Mostrando {len(failures)} de {global_failures} falhas da análise visual.")
            else:
                st.info("A lista de arquivos com falha não está disponível neste álbum. Confira o diagnóstico da preparação ou atualize o álbum.")
            st.caption("Confira se esses arquivos abrem no computador. Depois de corrigir a pasta ou os arquivos, atualize o álbum.")
        st.button("Gerenciar álbum", key=f"summary_manage_{key_prefix}_{album.output_dir}",
                  on_click=open_album_action, args=("Álbuns cadastrados", str(album.output_dir)))


@st.fragment(run_every=2)
def show_preparation_monitor(device: str = "cpu") -> None:
    albums = album_store.discover_albums()
    tracked = st.session_state.get("tracked_preparation")
    previous = st.session_state.get("preparation_states", {})
    current = {}
    refresh = False
    for album in albums:
        key = str(album.output_dir)
        if album.ready and key != tracked and previous.get(key) not in {"queued", "running"}:
            continue
        progress = preparation_status(album.output_dir)
        state = progress.get("state")
        current[key] = state
        if previous.get(key) in {"queued", "running"} and state not in {"queued", "running"}:
            refresh = True
            st.session_state["tracked_preparation"] = key
        with st.container(border=True):
            st.subheader(f"Preparação · {album.name}")
            if state == "completed":
                st.success("Álbum pronto para buscar.")
                show_album_preparation_summary(album, key_prefix="monitor")
                if st.button("Buscar neste álbum", key=f"monitor_use_{key}", on_click=use_album, args=(key,)):
                    st.rerun()
                if st.button("Fechar acompanhamento", key=f"monitor_close_{key}"):
                    st.session_state.pop("tracked_preparation", None)
                    st.rerun()
            else:
                labels = {
                    "starting": "Iniciando a preparação…",
                    "drive_listing": "Localizando fotos no Google Drive…",
                    "face_loading": "Etapa 1 de 2 · Carregando a análise de rostos…",
                    "face": "Etapa 1 de 2 · Analisando os rostos",
                    "global_loading": "Etapa 2 de 2 · Carregando a análise das imagens…",
                    "global": "Etapa 2 de 2 · Analisando as imagens inteiras",
                    "finalizing": "Salvando os índices e concluindo o álbum…",
                }
                if state in {"queued", "running"}:
                    st.info(labels.get(progress.get("stage"), "Preparação em andamento…"))
                    st.caption("Você pode navegar ou fechar esta aba e voltar. Mantenha a aplicação e o computador ligados.")
                elif state == "paused":
                    st.warning(progress.get("error") or "Downloads do Drive pausados. Você pode tentar continuar mais tarde.")
                elif state == "failed":
                    st.error("A preparação não foi concluída. Confira o acesso às fotos e use Preparar novamente.")
                    if progress.get("error"):
                        with st.expander("Motivo informado pela preparação"):
                            st.text(progress["error"])
                else:
                    st.warning("Preparação interrompida ou incompleta. Prepare novamente para liberar as buscas.")
                for stage, label in (("face", "Rostos"), ("global", "Imagens inteiras")):
                    total = progress.get(f"{stage}_total")
                    completed = progress.get(f"{stage}_completed", 0)
                    if total:
                        st.progress(min(completed / total, 1.0), text=f"{label}: {completed} de {total} fotos analisadas")
                    else:
                        st.caption(f"{label}: aguardando contagem das fotos")
                if progress.get("legacy"):
                    st.caption("Esta preparação começou antes do acompanhamento detalhado; a contagem parcial não está disponível.")
                if state not in {"queued", "running"}:
                    drive_link, _ = album_drive_source(album)
                    if drive_link:
                        if st.button("Continuar preparação", key=f"monitor_retry_{key}"):
                            try:
                                resume_drive_album(album.output_dir, device=device)
                            except OSError as exc:
                                show_user_error("Não foi possível continuar a preparação.", exc)
                            else:
                                st.session_state["tracked_preparation"] = key
                                st.rerun()
                    elif st.button("Preparar novamente", key=f"monitor_retry_{key}", on_click=open_album_action,
                                   args=("Preparar / atualizar", key)):
                        st.rerun()
                    log_path = album.output_dir / LOG_FILE
                    if log_path.is_file():
                        with st.expander("Detalhes para diagnóstico"), log_path.open("rb") as log:
                            log.seek(max(0, log_path.stat().st_size - 16000))
                            st.code(log.read().decode("utf-8", errors="replace"))
            if state in {"queued", "running"} and progress.get("started_at"):
                seconds = max(0, int(time.time() - progress["started_at"]))
                st.caption(f"Tempo decorrido: {seconds // 60} min {seconds % 60} s · atualização automática a cada 2 s")
    st.session_state["preparation_states"] = current
    if refresh:
        clear_album_caches()
        st.rerun()


def show_album_list(albums: list[Album]) -> None:
    if not albums:
        st.info("Adicione uma pasta de fotos deste computador ou do Google Drive.")
        st.button("Preparar meu primeiro álbum", type="primary", on_click=open_album_action, args=("Preparar / atualizar",))
        return
    for album in albums:
        available = album.photo_dir is None or album.photo_dir.is_dir()
        drive_link, max_images = album_drive_source(album)
        running = not album.ready and preparation_status(album.output_dir).get("state") in {"queued", "running"}
        with st.container(border=True):
            description, actions = st.columns([3, 2])
            with description:
                st.subheader(album.name)
                if not album.ready:
                    st.info("Em preparação · acompanhe o progresso acima" if running else "Preparação incompleta · prepare novamente")
                elif not available:
                    st.warning("Pasta de fotos indisponível · atualize o endereço")
                else:
                    summary = album_store.album_summary(album)
                    count = summary.get("images_scanned")
                    st.success(f"Pronto para buscar · {count} arquivos analisados" if count is not None else "Pronto para buscar")
                    indexed = summary.get("images_indexed")
                    if indexed is not None:
                        st.caption(f"{indexed} fotos disponíveis para busca visual")
                if drive_link:
                    st.link_button("Abrir pasta no Google Drive", drive_link)
                    if max_images is not None:
                        st.caption(f"Amostra de até {max_images} fotos")
                elif album.photo_dir:
                    st.caption(f"Pasta original: {album.photo_dir}")
            key = str(album.output_dir)
            with actions:
                st.button("Buscar neste álbum", key=f"use_{key}", disabled=not album.ready or not available,
                          on_click=use_album, args=(key,), type="primary", use_container_width=True)
                update, remove = st.columns(2)
                update.button("Atualizar", key=f"update_{key}", disabled=running, on_click=open_album_action, args=("Preparar / atualizar", key), use_container_width=True)
                remove.button("Remover", key=f"remove_{key}", disabled=running, on_click=open_album_action, args=("Remover", key), use_container_width=True)


def show_album_preparation(albums: list[Album], device: str) -> None:
    st.subheader("Preparar ou atualizar um álbum")
    st.caption("Faça isso na primeira vez ou quando suas fotos mudarem. Não é necessário repetir a preparação a cada busca.")
    by_key = {str(album.output_dir): album for album in albums}
    options = ["__new__", *by_key]
    if st.session_state.get("album_edit_selection") not in options:
        st.session_state["album_edit_selection"] = "__new__"
    key = st.selectbox("Qual álbum preparar?", options, key="album_edit_selection",
                       format_func=lambda item: "Adicionar novo álbum" if item == "__new__" else (
                           f"Atualizar {by_key[item].name}" if by_key[item].ready else f"Preparar: {by_key[item].name}"))
    selected = by_key.get(key)
    running = any_preparation_running()
    saved_drive_link, _ = album_drive_source(selected)
    drive = st.radio("Origem das fotos", ["Pasta no computador", "Link do Google Drive"],
                     index=int(bool(saved_drive_link)), key=f"album_source_{key}",
                     horizontal=True) == "Link do Google Drive"
    with st.form(f"album_preparation_{key}"):
        name = st.text_input("Nome do álbum", value=selected.name if selected else "", key=f"album_name_{key}", placeholder="Ex.: Família ou Viagem")
        name_error = st.empty()
        if drive:
            folder = st.text_input("Link da pasta do Google Drive",
                                   value=saved_drive_link or "",
                                   key=f"album_drive_link_{key}", placeholder="https://drive.google.com/drive/folders/…")
            st.caption("Use um link que permita leitura sem login. A preparação inclui todas as fotos compatíveis da pasta e das subpastas.")
        else:
            folder = st.text_input("Pasta com as fotos neste computador", value=str(selected.photo_dir) if selected and selected.photo_dir else "",
                                   key=f"album_folder_{key}", placeholder=r"C:\Users\SeuNome\Pictures\Meu álbum",
                                   help="Copie o endereço da pasta no Explorador de Arquivos e cole aqui. As subpastas também serão lidas.")
        folder_error = st.empty()
        st.caption("Fotos compatíveis: JPG/JPEG, PNG, BMP, WebP e HEIC/HEIF. Vídeos não são incluídos.")
        if selected:
            st.info("A atualização refaz os dados de busca deste álbum. Aguarde a conclusão para voltar a buscar.")
        if running:
            st.info("Há um álbum em preparação. Acompanhe o progresso acima antes de iniciar outro.")
        submitted = st.form_submit_button("Atualizar álbum" if selected else "Preparar álbum", type="primary", disabled=running, use_container_width=True)
    st.button("Voltar aos álbuns", key="cancel_preparation", on_click=open_album_action, args=("Álbuns cadastrados",))
    if not submitted:
        return
    invalid = False
    if not name.strip():
        name_error.error("Dê um nome ao álbum, por exemplo: Viagem.")
        invalid = True
    if not folder.strip():
        folder_error.error("Informe o link da pasta do Google Drive." if drive else "Informe a pasta que contém suas fotografias.")
        invalid = True
    elif not drive and not Path(folder.strip().strip('"')).is_dir():
        folder_error.error("Esta pasta não foi encontrada. Copie o endereço no Explorador de Arquivos e confira se a unidade está conectada.")
        invalid = True
    if invalid:
        return
    try:
        output = selected.output_dir if selected else album_store.album_output_dir(name)
        options = {"drive_link": folder.strip()} if drive else {}
        photo_dir = None if drive else Path(folder.strip().strip('"'))
        start_album_preparation(photo_dir, output, name, device=device, overwrite=selected is not None, **options)
    except ValueError as exc:
        st.error(str(exc))
        return
    except (OSError, AlbumPreparationError) as exc:
        show_user_error("Não foi possível iniciar a preparação. Confira o acesso à pasta das fotos e tente novamente.", exc)
        return
    st.session_state["tracked_preparation"] = str(output)
    st.session_state["pending_preparation"] = str(output)
    st.rerun()


def show_album_removal(albums: list[Album]) -> None:
    st.subheader("Remover um álbum da aplicação")
    if not albums:
        st.info("Não há álbuns cadastrados para remover.")
        return
    by_key = {str(album.output_dir): album for album in albums}
    if st.session_state.get("album_remove_selection") not in by_key:
        st.session_state["album_remove_selection"] = next(iter(by_key))
    key = st.selectbox("Álbum que deseja remover", list(by_key), key="album_remove_selection", format_func=lambda item: by_key[item].name)
    album = by_key[key]
    with st.container(border=True):
        st.warning(f"Remover {album.name} apaga somente os índices e registros gerados pela aplicação. As fotos originais ficam intactas.")
        st.caption("Para voltar a usar esse álbum, será necessário prepará-lo novamente.")
        with st.form(f"album_removal_{key}"):
            confirmed = st.checkbox(f"Confirmo que quero remover o álbum {album.name} da aplicação")
            submitted = st.form_submit_button("Remover álbum")
    st.button("Cancelar e voltar aos álbuns", on_click=open_album_action, args=("Álbuns cadastrados",))
    if not submitted:
        return
    if not confirmed:
        st.error("Marque a confirmação para remover o álbum. Se mudou de ideia, use Cancelar e voltar aos álbuns.")
        return
    try:
        album_store.remove_album(album.output_dir, confirmed=confirmed)
    except ValueError as exc:
        st.error(str(exc))
        return
    except OSError as exc:
        show_user_error("Não foi possível remover os índices do álbum. Confira se os arquivos estão em uso e tente novamente.", exc)
        return
    clear_album_caches()
    st.session_state["app_notice"] = f"Álbum {album.name} removido. As fotos originais foram preservadas."
    st.session_state["album_removed"] = True
    st.rerun()


def show_albums_page(albums: list[Album], device: str) -> None:
    overview, add = st.columns([3, 1])
    count_label = "1 álbum cadastrado" if len(albums) == 1 else f"{len(albums)} álbuns cadastrados"
    overview.write(f"**{count_label}** · prepare uma pasta para torná-la pesquisável.")
    add.button("Adicionar álbum", type="primary", on_click=open_album_action, args=("Preparar / atualizar",), use_container_width=True)
    if st.session_state.get("album_action") not in ALBUM_ACTIONS:
        st.session_state["album_action"] = "Álbuns cadastrados" if albums else "Preparar / atualizar"
    action = st.radio("Gerenciar álbuns", ALBUM_ACTIONS, key="album_action", horizontal=True)
    if action == "Álbuns cadastrados":
        show_album_list(albums)
    elif action == "Preparar / atualizar":
        show_album_preparation(albums, device)
    else:
        show_album_removal(albums)
