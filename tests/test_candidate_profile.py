"""Regression tests for the fictional candidate draft."""

from careersignal.candidate_profile import (
    SkillEvidence,
    extract_declared_skills,
    fictional_candidate_preview,
)


def test_preview_preserves_multiple_lines_for_the_same_skill() -> None:
    draft = fictional_candidate_preview()

    assert draft.review_status == "needs_review"
    assert draft.source == "fictional-cv-v1"
    python_mentions = [
        item.line for item in draft.skills if item.skill == "Python"
    ]
    assert python_mentions == [3, 4]


def test_declared_skills_keep_matched_evidence_only() -> None:
    assert extract_declared_skills(
        "Experience: Java\n SKILLS: FastAPI, UnknownTool\nGoals: Kubernetes"
    ) == (SkillEvidence("FastAPI", 2, "SKILLS: FastAPI, UnknownTool"),)


def test_empty_skills_produce_no_claims() -> None:
    assert extract_declared_skills("Skills: \nEducation: Example degree") == ()
