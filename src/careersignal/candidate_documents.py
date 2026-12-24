"""Extract text from the bundled fictional CV documents."""

from importlib.resources import files
from io import BytesIO
from subprocess import SubprocessError, run
from typing import Literal
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

DocumentFormat = Literal["pdf", "docx", "odt"]
SampleDocumentFormat = Literal["pdf", "docx"]
DOCUMENT_FORMATS = ("pdf", "docx", "odt")
SAMPLE_DOCUMENT_FORMATS = ("pdf", "docx")
_MAX_BYTES = 64 * 1024
_WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class CandidateDocumentError(ValueError):
    """The bundled CV could not be read."""


def _pdf_text(document: bytes) -> str:
    if not document.startswith(b"%PDF-"):
        raise CandidateDocumentError("Invalid fictional PDF sample")
    try:
        result = run(
            ["pdftotext", "-nopgbrk", "-enc", "UTF-8", "-", "-"],
            input=document,
            capture_output=True,
            check=True,
            timeout=5,
        )
    except FileNotFoundError as error:
        raise CandidateDocumentError(
            "Install pdftotext (poppler-utils on Ubuntu) for the PDF preview"
        ) from error
    except SubprocessError as error:
        raise CandidateDocumentError(
            "Could not read the PDF sample"
        ) from error
    return result.stdout.decode("utf-8")


def _docx_text(document: bytes) -> str:
    try:
        with ZipFile(BytesIO(document)) as archive:
            with archive.open("word/document.xml") as member:
                content = member.read(_MAX_BYTES + 1)
        if len(content) > _MAX_BYTES:
            raise CandidateDocumentError("DOCX sample text exceeds size limit")
        root = ElementTree.fromstring(content)
    except (BadZipFile, KeyError, ElementTree.ParseError) as error:
        raise CandidateDocumentError(
            "Invalid fictional DOCX sample"
        ) from error

    if root.tag != f"{_WORD_NS}document":
        raise CandidateDocumentError("Invalid fictional DOCX document content")
    return "\n".join(
        "".join(node.text or "" for node in paragraph.iter(f"{_WORD_NS}t"))
        for paragraph in root.iter(f"{_WORD_NS}p")
    )


def fictional_document_text(document_format: SampleDocumentFormat) -> str:
    """Load a fixed package resource. No caller-supplied paths are accepted."""
    if document_format not in SAMPLE_DOCUMENT_FORMATS:
        raise CandidateDocumentError("Choose PDF or DOCX")
    resource = files("careersignal").joinpath(
        "fixtures", f"alex-demo.{document_format}"
    )
    try:
        with resource.open("rb") as sample:
            document = sample.read(_MAX_BYTES + 1)
    except OSError as error:
        raise CandidateDocumentError("Could not open the CV sample") from error
    if len(document) > _MAX_BYTES:
        raise CandidateDocumentError("CV sample exceeds size limit")
    if document_format == "pdf":
        return _pdf_text(document)
    return _docx_text(document)
