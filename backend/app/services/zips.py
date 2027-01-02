"""ZIP files in library folders: which of them still wait, and whether their games are in the library already."""

from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import zipfile
import zlib
from pathlib import Path

from sqlalchemy import select

from app.library.formats import AMIGA_FORMATS
from app.models.db import Media

from .assembly64 import PLAYABLE_ORDER
from .catalog import MAX_TOTAL_BYTES
from .tidy import CLOUD_ONLY

log = logging.getLogger("c64.zips")
PLAYABLE = {*PLAYABLE_ORDER, *AMIGA_FORMATS}


def only_in_cloud(path: str) -> bool:
    """Reading such a file would make OneDrive & co. download it."""
    return bool(getattr(os.stat(path), "st_file_attributes", 0) & CLOUD_ONLY)


def all_here(sf, data: bytes) -> bool:  # noqa: ANN001
    """Every game file in this ZIP is in the library with the same contents (it was unpacked before, for example)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            members = [i for i in z.infolist() if not i.is_dir() and Path(i.filename).suffix.lower().lstrip(".") in PLAYABLE]
            if not members or sum(i.file_size for i in members) > MAX_TOTAL_BYTES:
                return False
            with sf() as s:
                sizes = {i.file_size for i in members}
                known: dict[int, list[str]] = {}
                for path, size in s.execute(select(Media.path, Media.size).where(
                        Media.storage == "local", Media.missing.is_(False), Media.size.in_(sizes))):
                    known.setdefault(size, []).append(path)
            if any(i.file_size not in known for i in members):
                return False
            hashes: dict[int, set[str]] = {}
            for i in members:
                if i.file_size not in hashes:
                    hashes[i.file_size] = {h for p in known[i.file_size] if (h := _hash(p))}
                with z.open(i) as src:
                    if hashlib.sha256(src.read(i.file_size + 1)).hexdigest() not in hashes[i.file_size]:
                        return False
            return True
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, zlib.error, EOFError, OSError, ValueError):
        return False                                # the import says what is wrong with it


def _hash(path: str) -> str | None:
    try:
        return None if only_in_cloud(path) else hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


class Handled:
    """The ZIP files that were dealt with, so a later scan does not offer them again. A changed file counts as new."""

    def __init__(self, file: Path):
        self.file = file
        self._known: dict[str, str] | None = None

    def _load(self) -> dict[str, str]:
        if self._known is None:
            try:
                known = json.loads(self.file.read_text(encoding="utf-8"))
                self._known = known if isinstance(known, dict) else {}
            except (OSError, ValueError):
                self._known = {}
        return self._known

    @staticmethod
    def _stamp(path: str) -> tuple[str, str]:
        st = os.stat(path)
        return os.path.normcase(os.path.abspath(path)), f"{st.st_size}:{st.st_mtime_ns}"

    def waiting(self, paths: list[str]) -> list[str]:
        out = []
        for p in paths:
            try:
                key, stamp = self._stamp(p)
            except OSError:
                continue
            if self._load().get(key) != stamp:
                out.append(p)
        return out

    def add(self, paths: list[str]) -> None:
        for p in paths:
            try:
                key, stamp = self._stamp(p)
            except OSError:
                continue
            self._load()[key] = stamp
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            part = self.file.with_suffix(".part")
            part.write_text(json.dumps(self._load(), ensure_ascii=False), encoding="utf-8")
            part.replace(self.file)
        except OSError as exc:                      # then they are offered once more
            log.warning("the list of ZIP files was not saved: %s", exc)
