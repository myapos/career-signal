"""Private Linux subprocess entry point for untrusted CV text extraction."""

import os
import resource
import subprocess
import sys
from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

MAX_FILE = 2 * 1024 * 1024
MAX_TEXT = 128 * 1024
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
ODT_MIMETYPE = b"application/vnd.oasis.opendocument.text"


def _validate_archive(archive: ZipFile) -> None:
    entries = archive.infolist()
    if (
        len(entries) > 256
        or len(set(archive.namelist())) != len(entries)
        or sum(item.file_size for item in entries) > 16 * 1024 * 1024
        or any(
            item.flag_bits & 1
            or item.compress_type not in (ZIP_DEFLATED, ZIP_STORED)
            or item.filename.lower().endswith("vbaproject.bin")
            for item in entries
        )
    ):
        raise ValueError


def _xml_root(xml: bytes) -> ElementTree.Element:
    if len(xml) > MAX_FILE or b"<!DOCTYPE" in xml or b"\x00" in xml:
        raise ValueError
    return ElementTree.fromstring(xml.decode("utf-8"))


def docx_text(data: bytes) -> bytes:
    """Read only the main document, never resolve links or unpack paths."""
    if not data.startswith(b"PK\x03\x04"):
        raise ValueError
    with ZipFile(BytesIO(data)) as archive:
        _validate_archive(archive)
        types = archive.read("[Content_Types].xml")
        if b"wordprocessingml.document.main+xml" not in types:
            raise ValueError
        xml = archive.read("word/document.xml")
    root = _xml_root(xml)
    if root.tag != WORD + "document" or root.find(WORD + "body") is None:
        raise ValueError
    lines = []
    for paragraph in root.iter(WORD + "p"):
        lines.append(
            "".join(
                node.text or "" if node.tag == WORD + "t" else " "
                for node in paragraph.iter()
                if node.tag in (WORD + "t", WORD + "tab", WORD + "br")
            )
        )
    return "\n".join(lines).encode()


def odt_text(data: bytes) -> bytes:
    """Read text paragraphs from an unencrypted ODT package."""
    if not data.startswith(b"PK\x03\x04"):
        raise ValueError
    with ZipFile(BytesIO(data)) as archive:
        _validate_archive(archive)
        entries = archive.infolist()
        if (
            not entries
            or entries[0].filename != "mimetype"
            or entries[0].compress_type != ZIP_STORED
            or archive.read("mimetype") != ODT_MIMETYPE
            or any(
                item.filename.lower().startswith(("basic/", "scripts/"))
                for item in entries
            )
        ):
            raise ValueError
        if "META-INF/manifest.xml" in archive.namelist():
            manifest = archive.read("META-INF/manifest.xml").lower()
            if b"encryption-data" in manifest:
                raise ValueError
        xml = archive.read("content.xml")
    root = _xml_root(xml)
    if root.tag != OFFICE + "document-content":
        raise ValueError
    body = root.find(f"{OFFICE}body/{OFFICE}text")
    if body is None:
        raise ValueError

    lines = []
    for paragraph in body.iter():
        if paragraph.tag not in (TEXT + "p", TEXT + "h"):
            continue
        parts = []
        for node in paragraph.iter():
            if node.tag == TEXT + "s":
                count = node.get(TEXT + "c", "1")
                if not count.isdecimal() or len(count) > 6:
                    raise ValueError
                parts.append(" " * min(int(count), MAX_TEXT + 1))
            elif node.tag in (TEXT + "tab", TEXT + "line-break"):
                parts.append(" ")
            elif node.text:
                parts.append(node.text)
            if node.tail:
                parts.append(node.tail)
        lines.append("".join(parts))
    return "\n".join(lines).encode()


def pdf_text(data: bytes) -> bytes:
    """Read a text PDF through Poppler with bounded pipe output."""
    if (
        not data.startswith(b"%PDF-")
        or not data.rstrip().endswith(b"%%EOF")
        or b"/Encrypt" in data
    ):
        raise ValueError
    # Use an anonymous memory file so the input cannot block the output pipe.

    with os.fdopen(os.memfd_create("cv"), "w+b") as source:
        source.write(data)
        source.seek(0)
        with subprocess.Popen(
            ["/usr/bin/pdftotext", "-nopgbrk", "-enc", "UTF-8", "-", "-"],
            stdin=source,
            stdout=subprocess.PIPE,
        ) as process:
            assert process.stdout
            output = process.stdout.read(MAX_TEXT + 1)
            if len(output) > MAX_TEXT:
                process.kill()
                raise ValueError
            if process.wait():
                raise ValueError
            return output


def main() -> None:
    """Bound the worker and its children before touching document bytes."""
    if len(sys.argv) != 2 or sys.argv[1] not in ("pdf", "docx", "odt"):
        raise ValueError
    for limit, value in (
        # Poppler needs headroom for its mapped libraries and font data on
        # hosted runners; the outer process still caps the file, CPU and time.
        (resource.RLIMIT_AS, 512 * 1024 * 1024),
        (resource.RLIMIT_CPU, 3),
        (resource.RLIMIT_CORE, 0),
        (resource.RLIMIT_FSIZE, MAX_FILE),
        (resource.RLIMIT_NOFILE, 32),
    ):
        resource.setrlimit(limit, (value, value))
    data = sys.stdin.buffer.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError
    kind = sys.argv[1]
    if kind == "pdf":
        output = pdf_text(data)
    elif kind == "docx":
        output = docx_text(data)
    else:
        output = odt_text(data)
    if len(output) > MAX_TEXT:
        raise ValueError
    sys.stdout.buffer.write(output)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(1)
