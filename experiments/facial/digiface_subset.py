"""Read a small fixed subset from Microsoft's public DigiFace archive."""

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen
from zipfile import ZipFile

URL = (
    "https://facesyntheticspubwedata.z6.web.core.windows.net/wacv-2023/"
    "subjects_100000-133332_5_imgs.zip"
)
ETAG = '"0x8DD0F91A40CD256"'
ARCHIVE_LENGTH = 3_399_664_847
BYTE_LIMIT = 64 * 1024 * 1024
BUFFER_SIZE = 256 * 1024


class RangeFile(io.RawIOBase):
    def __init__(self):
        super().__init__()
        self.position = 0
        self.transferred = 0
        self.buffer_start = 0
        self.buffer = b""

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        origins = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: ARCHIVE_LENGTH}
        self.position = origins[whence] + offset
        if self.position < 0:
            raise ValueError("Negative archive offset")
        return self.position

    def read(self, size=-1):
        remaining = max(0, ARCHIVE_LENGTH - self.position)
        size = remaining if size < 0 else min(size, remaining)
        if not size:
            return b""
        offset = self.position - self.buffer_start
        if offset < 0 or offset + size > len(self.buffer):
            length = min(remaining, max(size, BUFFER_SIZE))
            if self.transferred + length > BYTE_LIMIT:
                raise ValueError("Archive subset exceeded the download budget")
            end = self.position + length - 1
            headers = {"Range": f"bytes={self.position}-{end}", "If-Match": ETAG}
            with urlopen(Request(URL, headers=headers), timeout=30) as response:
                expected_range = f"bytes {self.position}-{end}/{ARCHIVE_LENGTH}"
                if (response.status != 206 or response.headers.get("ETag") != ETAG
                        or response.headers.get("Content-Range") != expected_range):
                    raise ValueError("Unexpected remote archive response")
                payload = response.read(length + 1)
                if len(payload) != length:
                    raise OSError("Incomplete archive response")
            self.transferred += length
            self.buffer_start = self.position
            self.buffer = payload
            offset = 0
        self.position += size
        return self.buffer[offset:offset + size]


def download(destination):
    destination.mkdir(parents=True, exist_ok=True)
    identities = range(100000, 100024)
    entries = {}
    with RangeFile() as remote, ZipFile(remote) as archive:
        names = {PurePosixPath(name).parts[-2:]: name for name in archive.namelist()
                 if name.endswith(".png")}
        for identity in identities:
            for view in range(5):
                relative = (str(identity), f"{view}.png")
                pixels = archive.read(names[relative])
                target = destination.joinpath(*relative)
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(pixels)
                entries["/".join(relative)] = hashlib.sha256(pixels).hexdigest()
        print(json.dumps({"etag": ETAG, "bytes_downloaded": remote.transferred,
                          "files": entries}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    download(parser.parse_args().destination)
