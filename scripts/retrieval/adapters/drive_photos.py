"""Read link-shared Drive albums without keeping local copies of the photos."""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import requests

ROOT = Path(__file__).resolve().parents[3]
DRIVE_PATH = ROOT / "__fotuni_drive__"
DRIVE_HOST = "drive.google.com"
INVENTORY = "drive_photos.json"
MAX_PHOTO_BYTES = 128 * 1024 * 1024
ID = r"[A-Za-z0-9_-]{10,}"
FOLDER = re.compile(rf"/drive/(?:u/[0-9]+/)?folders/({ID})/?")
FILE = re.compile(rf"/file/(?:u/[0-9]+/)?d/({ID})(?:/view)?/?")
INVENTORY_ENTRY = re.compile(rf'{DRIVE_PATH.name}/({ID})/([^<>:"/\\|?*\x00-\x1f]+)')
DRIVE_PAUSE_EXIT = 75


class DriveDownloadPaused(OSError):
    """A Drive-wide or transient failure that must not count as a bad photo."""


def folder_id(url: str) -> str:
    parsed = urlsplit(url.strip())
    match = FOLDER.fullmatch(parsed.path)
    if parsed.scheme != "https" or parsed.netloc != DRIVE_HOST or not match:
        raise ValueError("Cole um link de pasta do Google Drive.")
    return match[1]


class FolderListing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.entries = []
        self.href = ""
        self.title = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.href = attrs.get("href", "")
            self.title = None
        elif self.href and "flip-entry-title" in (attrs.get("class") or "").split():
            self.title = []

    def handle_data(self, data):
        if self.title is not None:
            self.title.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            if self.title:
                self.entries.append((self.href, "".join(self.title).strip()))
            self.href = ""
            self.title = None


def list_drive_photos(link: str, extensions: tuple[str, ...], limit: int | None) -> list[str]:
    pending = [folder_id(link)]
    visited = set()
    photos = {}
    with requests.Session() as session:
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            with session.get(f"https://{DRIVE_HOST}/embeddedfolderview",
                             params={"id": current}, timeout=(10, 25)) as response:
                response.raise_for_status()
                if urlsplit(response.url).hostname != DRIVE_HOST:
                    raise OSError("O Drive pediu login. Use um link que permita leitura sem login.")
                listing = FolderListing()
                listing.feed(response.content.decode("utf-8"))
            children = []
            for href, name in listing.entries:
                location = urlsplit(href)
                if location.netloc != DRIVE_HOST:
                    continue
                folder = FOLDER.fullmatch(location.path)
                if folder:
                    children.append(folder[1])
                    continue
                file = FILE.fullmatch(location.path)
                filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
                if file and Path(filename).suffix.lower() in extensions:
                    photos.setdefault(file[1], f"{DRIVE_PATH.name}/{file[1]}/{filename}")
                    if limit is not None and len(photos) >= limit:
                        return list(photos.values())
            pending.extend(reversed(children))
    return list(photos.values())


def read_drive_inventory(album_dir: Path, requested: Path | None = None) -> tuple[list[Path], bytes]:
    inventory = album_dir.resolve() / INVENTORY
    if (requested is not None and requested.absolute() != inventory) or inventory.resolve() != inventory:
        raise ValueError("Use o inventário do Drive que pertence ao próprio álbum.")
    raw_inventory = inventory.read_bytes()
    entries = json.loads(raw_inventory)
    if not isinstance(entries, list):
        raise ValueError("O inventário do Drive precisa conter uma lista de fotos.")
    paths = []
    for entry in entries:
        match = INVENTORY_ENTRY.fullmatch(entry) if isinstance(entry, str) else None
        if match is None or match[2] != match[2].strip(" .") or not match[2]:
            raise ValueError("O inventário contém uma referência inválida do Drive.")
        paths.append(DRIVE_PATH / match[1] / match[2])
    return paths, raw_inventory


def drive_photo_id(path: Path) -> str | None:
    if path.parent.parent == DRIVE_PATH and re.fullmatch(ID, path.parent.name):
        return path.parent.name
    return None


@contextmanager
def materialize_photo(path: Path):
    """Give local decoders a short-lived file when the photo lives in Drive."""
    identifier = drive_photo_id(path)
    if identifier is None:
        yield path
        return
    with TemporaryDirectory(prefix="fotuni-drive-") as temporary:
        local = Path(temporary) / f"photo{path.suffix}"
        try:
            with requests.get("https://drive.usercontent.google.com/download",
                              params={"id": identifier, "export": "download", "confirm": "t"},
                              stream=True, timeout=(10, 30)) as response:
                if response.status_code == 429:
                    raise DriveDownloadPaused("O Google Drive limitou os downloads. Tente continuar mais tarde.")
                if isinstance(response.status_code, int) and response.status_code >= 500:
                    raise DriveDownloadPaused("O Google Drive está temporariamente indisponível. Tente continuar mais tarde.")
                if "Content-Disposition" not in response.headers:
                    body = response.raw.read(65536, decode_content=True).lower()
                    if b"quota exceeded" in body or b"too many users" in body:
                        raise DriveDownloadPaused("A cota de download do Google Drive foi excedida. Tente continuar quando o Drive voltar a liberar os downloads.")
                    response.raise_for_status()
                    raise OSError("O Drive não disponibilizou o arquivo original para download.")
                response.raise_for_status()
                size = 0
                with local.open("wb") as handle:
                    for chunk in response.iter_content(256 * 1024):
                        size += len(chunk)
                        if size > MAX_PHOTO_BYTES:
                            raise OSError("A foto do Drive excede o limite de 128 MiB.")
                        handle.write(chunk)
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError) as exc:
            raise DriveDownloadPaused("Houve uma falha de conexão com o Google Drive. Verifique a internet e tente continuar.") from exc
        yield local
