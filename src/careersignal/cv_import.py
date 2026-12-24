"""Build temporary, evidence-backed suggestions from a private CV."""

import os
import signal
import subprocess
import sys
from pathlib import Path

from careersignal.candidate_documents import (
    DOCUMENT_FORMATS,
    CandidateDocumentError,
    DocumentFormat,
)
from careersignal.candidate_profile import CandidateDraft, SkillEvidence
from careersignal.cv_worker import MAX_FILE, MAX_TEXT
from careersignal.skill_evidence import skill_positions


def preview_cv(data: bytes, kind: DocumentFormat) -> CandidateDraft:
    """Run a fresh worker without inheriting application secrets."""
    if not data or len(data) > MAX_FILE or kind not in DOCUMENT_FORMATS:
        raise CandidateDocumentError("Invalid CV")
    try:
        with subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                str(Path(__file__).with_name("cv_worker.py")),
                kind,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={"LANG": "C.UTF-8"},
            start_new_session=True,
            cwd="/",
        ) as worker:
            try:
                output, _ = worker.communicate(data, timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(worker.pid, signal.SIGKILL)
                raise CandidateDocumentError(
                    "CV processing timed out"
                ) from None
            if worker.returncode or len(output) > MAX_TEXT:
                raise CandidateDocumentError("Unreadable CV")
            text = output.decode("utf-8")
    except (OSError, UnicodeError) as error:
        raise CandidateDocumentError("CV processing unavailable") from error
    if not text.strip():
        raise CandidateDocumentError("No readable text")
    return suggest_skills(text, kind)


def suggest_skills(text: str, kind: DocumentFormat) -> CandidateDraft:
    """Show the first supporting excerpt for each distinct skill."""
    evidence: dict[str, SkillEvidence] = {}
    for number, line in enumerate(text.splitlines(), 1):
        for skill, offset in skill_positions(line).items():
            if skill not in evidence:
                excerpt = line[max(0, offset - 80) : offset + 140].strip()
                evidence[skill] = SkillEvidence(skill, number, excerpt)
    return CandidateDraft(
        f"cv.{kind}", "needs_review", tuple(evidence.values())
    )
