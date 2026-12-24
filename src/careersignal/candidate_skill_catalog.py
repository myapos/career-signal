"""Vocabulary for manually selecting candidate skills."""

from careersignal.skill_evidence import SKILL_TERMS

_PROFILE_SKILLS = (
    "Accessibility",
    "Agile",
    "Bash",
    "Business analysis",
    "CI/CD",
    "CSS",
    "Excel",
    "Figma",
    "Git",
    "Go",
    "GraphQL",
    "HTML",
    "Kotlin",
    "Linux",
    "Next.js",
    "PHP",
    "Playwright",
    "Power BI",
    "PowerShell",
    "Product management",
    "Project management",
    "R",
    "REST APIs",
    "Ruby",
    "Rust",
    "Scala",
    "Scrum",
    "Snowflake",
    "Swift",
    "Tableau",
    "Technical writing",
    "UX research",
)


CANDIDATE_SKILL_CATALOG = tuple(
    sorted(set(_PROFILE_SKILLS).union(SKILL_TERMS), key=str.casefold)
)
