"""Tests for the bundled candidate import formats."""

from shutil import which

import pytest

from careersignal.candidate_documents import (
    SampleDocumentFormat,
    fictional_document_text,
)
from careersignal.candidate_profile import (
    FICTIONAL_CV,
    extract_declared_skills,
)


@pytest.mark.parametrize("document_format", ["docx", "pdf"])
def test_document_retains_skill_evidence(
    document_format: SampleDocumentFormat,
) -> None:
    if document_format == "pdf" and which("pdftotext") is None:
        pytest.skip("Install pdftotext to test the PDF preview")
    text = fictional_document_text(document_format)

    assert text.strip() == FICTIONAL_CV.strip()
    assert extract_declared_skills(text) == extract_declared_skills(
        FICTIONAL_CV
    )


def test_fictional_candidate_api() -> None:
    import asyncio

    from httpx import ASGITransport, AsyncClient

    from careersignal.api import app

    async def verify() -> None:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/candidate/fictional")

        assert response.status_code == 200
        assert response.json()["source"] == "fictional-cv-v1.docx"
        assert response.json()["review_status"] == "needs_review"
        assert response.json()["skills"][0]["line"] == 3

    asyncio.run(verify())
