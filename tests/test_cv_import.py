"""Private CV parsing uses synthetic input only."""

import os
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

import pytest

from careersignal.candidate_documents import (
    CandidateDocumentError,
    DocumentFormat,
)
from careersignal.cv_import import preview_cv, suggest_skills
from careersignal.cv_worker import MAX_FILE, pdf_text

FIXTURES = Path(__file__).parents[1] / "src/careersignal/fixtures"
ODF_OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
ODF_TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


def odt_package(
    content: bytes,
    mimetype: bytes = b"application/vnd.oasis.opendocument.text",
    extra_files: tuple[tuple[str, bytes], ...] = (),
) -> bytes:
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr("mimetype", mimetype, ZIP_STORED)
        archive.writestr("content.xml", content, ZIP_DEFLATED)
        for name, value in extra_files:
            archive.writestr(name, value, ZIP_DEFLATED)
    return data.getvalue()


@pytest.mark.parametrize("kind", ["pdf", "docx"])
def test_preview_document(kind: DocumentFormat) -> None:
    """Return one supporting excerpt per skill from either format."""
    result = preview_cv((FIXTURES / f"alex-demo.{kind}").read_bytes(), kind)
    assert {item.skill for item in result.skills} == {
        "Python",
        "FastAPI",
        "SQL",
        "Docker",
    }
    assert len(result.skills) == 4
    assert all(item.skill in item.excerpt for item in result.skills)


def test_pdf_without_memfd_create(monkeypatch: pytest.MonkeyPatch) -> None:
    """Extract a large PDF without Python's optional memfd support."""
    monkeypatch.delattr(os, "memfd_create", raising=False)
    data = (FIXTURES / "alex-demo.pdf").read_bytes() + b" " * (1024 * 1024)
    assert b"Python" in pdf_text(data)


def test_experience_evidence() -> None:
    """Use experience lines and preserve context in a long paragraph."""
    result = suggest_skills("Demo\n" + "work " * 90 + "Built on k8s", "pdf")
    assert result.skills[0].skill == "Kubernetes"
    assert result.skills[0].line == 2
    assert "Built on k8s" in result.skills[0].excerpt


def test_preview_odt_paragraphs_and_inline_text() -> None:
    xml = (
        f'<office:document-content xmlns:office="{ODF_OFFICE}" '
        f'xmlns:text="{ODF_TEXT}"><office:body><office:text>'
        "<text:p>Built with <text:span>Python</text:span> and"
        "<text:s/>FastAPI</text:p>"
        "<text:h>Skills</text:h>"
        "<text:p>Used <text:span>k8s</text:span></text:p>"
        "</office:text></office:body></office:document-content>"
    ).encode()

    result = preview_cv(odt_package(xml), "odt")
    evidence = {item.skill: item for item in result.skills}
    assert set(evidence) == {"Python", "FastAPI", "Kubernetes"}
    assert evidence["Python"].line == 1
    assert evidence["FastAPI"].line == 1
    assert evidence["Kubernetes"].line == 3
    assert "and FastAPI" in evidence["FastAPI"].excerpt


@pytest.mark.parametrize(
    "data",
    [
        b"invalid",
        odt_package(b"<invalid>"),
        odt_package(b"<wrong/>"),
        odt_package(
            b"<office:document-content "
            b"xmlns:office='urn:oasis:names:tc:opendocument:xmlns:office:1.0'/>",
            mimetype=b"application/vnd.oasis.opendocument.text-template",
        ),
        odt_package(
            b"<office:document-content "
            b"xmlns:office='urn:oasis:names:tc:opendocument:xmlns:office:1.0'/>",
            extra_files=(("Basic/Standard/Module1.xml", b"macro"),),
        ),
        odt_package(
            b"<office:document-content "
            b"xmlns:office='urn:oasis:names:tc:opendocument:xmlns:office:1.0'/>",
            extra_files=(
                (
                    "META-INF/manifest.xml",
                    b"<manifest:encryption-data/>",
                ),
            ),
        ),
    ],
)
def test_rejects_malformed_or_unsupported_odt(data: bytes) -> None:
    with pytest.raises(CandidateDocumentError):
        preview_cv(data, "odt")


def test_rejects_oversized_odt_archive() -> None:
    data = odt_package(
        b"<office:document-content "
        b"xmlns:office='urn:oasis:names:tc:opendocument:xmlns:office:1.0'/>",
        extra_files=(("expanded.bin", b"x" * (17 * 1024 * 1024)),),
    )
    with pytest.raises(CandidateDocumentError):
        preview_cv(data, "odt")


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"invalid",
        b"%PDF-1.7\n/Encrypt\n%%EOF",
        b"A" * (MAX_FILE + 1),
        (FIXTURES / "alex-demo.docx").read_bytes(),
    ],
)
def test_bad_pdf(data: bytes) -> None:
    with pytest.raises(CandidateDocumentError):
        preview_cv(data, "pdf")


@pytest.mark.parametrize(
    "xml",
    [
        b"<!DOCTYPE x><x/>",
        b"<invalid>",
        b"<html/>",
        b"x" * (MAX_FILE + 1),
        b"x" * (17 * 1024 * 1024),
    ],
)
def test_bad_docx(xml: bytes) -> None:
    data = BytesIO()
    with ZipFile(data, "w", ZIP_DEFLATED) as archive:
        archive.writestr(
            "[Content_Types].xml", "wordprocessingml.document.main+xml"
        )
        archive.writestr("word/document.xml", xml)
    with pytest.raises(CandidateDocumentError):
        preview_cv(data.getvalue(), "docx")


def test_timeout_cleanup(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stop the worker process group on timeout and return a safe error."""
    import subprocess

    def timeout(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired("worker", 5)

    monkeypatch.setattr(subprocess.Popen, "communicate", timeout)
    with pytest.raises(CandidateDocumentError, match="timed out"):
        preview_cv(b"fictional", "pdf")
