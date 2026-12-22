"""ZIP uploads: contents, umlauts, junk files, limits, broken and locked archives."""

import io
import zipfile

from deal_screener import uploads
from deal_screener.uploads import expand_uploads


def _zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def test_zip_becomes_its_documents_with_unique_names():
    data = _zip({"x/Projekt Hafermühle.txt": b"1", "y/Projekt Hafermühle.txt": b"2", "__MACOSX/x/._a.txt": b"", "x/.DS_Store": b"",
                 "bild.png": b"p"})
    files, problems = expand_uploads([("einzeln.txt", b"0"), ("paket.ZIP", data)])
    assert files == [("einzeln.txt", b"0"), ("Projekt Hafermühle.txt", b"1"), ("Projekt Hafermühle (2).txt", b"2")]
    assert problems == ["bild.png (aus paket.ZIP): Dateityp wird nicht unterstützt"]


def test_umlauts_without_the_utf8_flag():
    for encoding in ("utf-8", "cp850"):
        info = zipfile.ZipInfo("Mühle.txt".encode(encoding).decode("cp437"))
        info.flag_bits = 0
        assert uploads._entry_name(info) == "Mühle.txt"


def test_bad_archives_are_named_and_do_not_raise(monkeypatch):
    assert "beschädigt" in expand_uploads([("a.zip", b"kein zip")])[1][0]
    assert "keine Dateien" in expand_uploads([("a.zip", _zip({}))])[1][0]
    locked = bytearray(_zip({"a.txt": b"geheim"}))
    locked[6] |= 1                                             # encryption flag, local and central header
    locked[locked.index(b"PK\x01\x02") + 8] |= 1
    assert "Passwort" in expand_uploads([("a.zip", bytes(locked))])[1][0]
    monkeypatch.setattr(uploads, "MAX_ZIP_BYTES", 3)
    assert "zu groß" in expand_uploads([("a.zip", _zip({"a.txt": b"12345"}))])[1][0]
