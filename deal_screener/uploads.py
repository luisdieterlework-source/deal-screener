"""Unpack uploads: a ZIP archive becomes its documents, every document gets a unique name."""

from __future__ import annotations

import io
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath

from deal_screener.documents import SUPPORTED_TYPES

UPLOAD_TYPES = (*SUPPORTED_TYPES, "zip")
MAX_ZIP_FILES = 200
MAX_ZIP_BYTES = 300 * 1024 * 1024   # unpacked, protects against archives that explode in memory


def _entry_name(info: zipfile.ZipInfo) -> str:
    """File name with correct umlauts: many tools write UTF-8 or a Windows code page without saying so."""
    name = info.filename
    if not info.flag_bits & 0x800:
        raw = name.encode("cp437", errors="replace")
        try:
            name = raw.decode("utf-8")
        except UnicodeDecodeError:
            name = raw.decode("cp850", errors="replace")
    return unicodedata.normalize("NFC", name.replace("\\", "/"))


def _unzip(archive: str, data: bytes) -> tuple[list[tuple[str, bytes]], list[str]]:
    files: list[tuple[str, bytes]] = []
    problems: list[str] = []
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return [], [f"{archive}: ZIP-Datei ist beschädigt"]
    with zf:
        entries = []
        for info in zf.infolist():
            path = PurePosixPath(_entry_name(info))
            hidden = any(part.startswith((".", "__MACOSX", "~$")) for part in path.parts)
            if not info.is_dir() and not hidden and path.name.lower() not in ("thumbs.db", "desktop.ini"):
                entries.append((path.name, info))
        if len(entries) > MAX_ZIP_FILES or sum(i.file_size for _, i in entries) > MAX_ZIP_BYTES:
            return [], [f"{archive}: zu groß (höchstens {MAX_ZIP_FILES} Dateien und {MAX_ZIP_BYTES // 1024 ** 2} MB entpackt)"]
        for name, info in entries:
            if Path(name).suffix.lower().lstrip(".") not in SUPPORTED_TYPES:
                problems.append(f"{name} (aus {archive}): Dateityp wird nicht unterstützt")
                continue
            try:
                files.append((name, zf.read(info)))
            except RuntimeError:       # zipfile raises this for encrypted entries
                problems.append(f"{name} (aus {archive}): mit Passwort geschützt")
            except (zipfile.BadZipFile, NotImplementedError, OSError, EOFError, ValueError) as exc:
                problems.append(f"{name} (aus {archive}): konnte nicht entpackt werden ({exc})")
    if not files and not problems:
        problems.append(f"{archive}: enthält keine Dateien")
    return files, problems


def expand_uploads(uploads: list[tuple[str, bytes]]) -> tuple[list[tuple[str, bytes]], list[str]]:
    """Replace ZIP archives by their documents. Returns (name, bytes) with unique names, and what was skipped."""
    files: list[tuple[str, bytes]] = []
    problems: list[str] = []
    for name, data in uploads:
        if name.lower().endswith(".zip"):
            inner, bad = _unzip(name, data)
            files += inner
            problems += bad
        else:
            files.append((name, data))
    seen: set[str] = set()
    unique = []
    for name, data in files:
        path, label, n = Path(name), name, 2
        while label in seen:
            label, n = f"{path.stem} ({n}){path.suffix}", n + 1
        seen.add(label)
        unique.append((label, data))
    return unique, problems
