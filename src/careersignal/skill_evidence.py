"""Extract a versioned vocabulary from untrusted Jobicy description HTML."""

import re
from dataclasses import dataclass
from html.parser import HTMLParser

DESCRIPTION_SKILL_VERSION = "jobicy.jobDescription/v7"

SKILL_TERMS = {
    "Accessibility": r"accessibility|a11y",
    "Airflow": r"apache airflow",
    "Agile": r"agile",
    "Angular": r"angular(?:[.]js|js)",
    "Ansible": r"ansible",
    "ASP.NET": r"asp[.]net(?:\s+core)?",
    "AWS": r"aws|amazon web services",
    "Azure": r"azure",
    "Bash": r"bash",
    "Business analysis": r"business\s+(?:analysis|analyst)",
    "C#": r"c#",
    "C++": r"c[+][+]",
    "CI/CD": r"ci/cd",
    "Core Web Vitals": r"core web vitals",
    "CSS": r"css[23]?|cascading style sheets",
    "CSS Modules": r"css modules",
    "Cypress": r"cypress",
    "dbt": r"dbt",
    "Django": r"django",
    "Databricks": r"databricks",
    "Docker": r"docker",
    "Elasticsearch": r"elasticsearch",
    "Excel": r"excel",
    "FastAPI": r"fastapi",
    "Figma": r"figma",
    "Flask": r"flask",
    "GCP": r"gcp|google cloud platform",
    "Git": r"git",
    "GitHub Actions": r"github\s+actions",
    "Go": r"golang",
    "Grafana": r"grafana",
    "GraphQL": r"graphql|wpgraphql",
    "Haystack": r"haystack",
    "HTML": r"html5?",
    "Java": r"java",
    "JavaScript": r"javascript",
    "Jenkins": r"jenkins",
    "Jest": r"jest",
    "Kafka": r"(?:apache\s+)?kafka",
    "Kubernetes": r"kubernetes|k8s",
    "Kotlin": r"kotlin",
    "LangChain": r"langchain",
    "LangGraph": r"langgraph",
    "Linux": r"linux",
    "Matplotlib": r"matplotlib",
    ".NET": r"(?<!asp)[.]net|dotnet",
    "MongoDB": r"mongodb",
    "MySQL": r"mysql",
    "Next.js": r"next[.]js|nextjs",
    "Node.js": r"node[.]js|nodejs",
    "NumPy": r"numpy",
    "ONNX": r"onnx",
    "pandas": r"pandas",
    "PHP": r"php",
    "Playwright": r"playwright",
    "Power BI": r"power\s*bi",
    "PowerShell": r"powershell|power\s+shell",
    "PostgreSQL": r"postgres(?:ql)?",
    "Prometheus": r"prometheus",
    "Product management": r"product\s+(?:management|manager)",
    "Project management": r"project\s+(?:management|manager)",
    "Pydantic": r"pydantic",
    "Python": r"python",
    "PyTorch": r"pytorch",
    "R": r"rstudio",
    "React": r"react[.]js|reactjs",
    "React Testing Library": r"react testing library",
    "Redis": r"redis",
    "REST APIs": r"rest(?:ful)?(?:\s+web)?\s+apis?",
    "Ruby": r"ruby",
    "Rust": r"rust",
    "Sass": r"sass|scss",
    "Scala": r"scala",
    "Server-side rendering": r"server[- ]side rendering|ssr",
    "SciPy": r"scipy",
    "Seaborn": r"seaborn",
    "Spark": r"apache spark|pyspark",
    "SQL": r"sql(?!\s+alchemy(?:$|[^a-zA-Z0-9_]))",
    "SQLAlchemy": r"sql\s*alchemy",
    "Static site generation": r"static (?:site )?generation|ssg",
    "Storybook": r"storybook",
    "Spring Boot": r"spring\s+boot(?!\s*camps?\b)",
    "Scrum": r"scrum",
    "Snowflake": r"snowflake",
    "Swift": r"swift",
    "Tableau": r"tableau",
    "TensorFlow": r"tensorflow",
    "Technical writing": r"technical\s+writing",
    "Terraform": r"terraform",
    "TypeScript": r"typescript",
    "UX research": r"ux\s+research(?:er)?",
    "Vitest": r"vitest",
    "Vue": r"vue[.]js|vuejs",
    "WordPress": r"wordpress",
}

_DESCRIPTION_ALIASES = {
    "Go": (
        r"|(?-i:Go)(?=\s+(?:developer|engineer|programming|"
        r"language|services))"
    ),
    "R": (
        r"|(?-i:R)(?=\s+(?:programming|language|developer|"
        r"engineer|analytics))"
    ),
    "Angular": r"|(?-i:Angular)",
    "React": r"|(?-i:React)(?!\s+to\b)",
}

_DESCRIPTION_PATTERNS = {
    label: re.compile(
        rf"(?<!\w)(?:{terms}{_DESCRIPTION_ALIASES.get(label, '')})(?!\w)",
        re.IGNORECASE,
    )
    for label, terms in SKILL_TERMS.items()
}


_REQUIRED_HEADINGS = {
    "requirements",
    "required qualifications",
    "minimum qualifications",
    "required skills",
    "must have",
    "must haves",
}
_PREFERRED_HEADINGS = {
    "nice to have",
    "nice to haves",
    "preferred qualifications",
    "preferred skills",
    "bonus points",
}
_EXPLICIT_BLOCKS = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6"}
_LIST_TAGS = {"ol", "ul"}
_TEXT_BOUNDARIES = _EXPLICIT_BLOCKS | _LIST_TAGS | {"br"}
_AMBIGUOUS_ITEM = re.compile(
    r"\b(?:or|optional|preferred|a plus|nice to have|"
    r"not|no|equivalent|bonus)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DescriptionSkillEvidence:
    """Tracked mentions and headings supporting explicit priorities."""

    skills: tuple[str, ...]
    required: dict[str, str]
    preferred: dict[str, str]


class _DescriptionText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.blocks: list[tuple[str, str]] = []
        self.pending: list[str] = []
        self.block_tag = ""
        self.hidden: str | None = None
        self.list_depth = 0

    def _finish_block(self) -> None:
        text = "".join(self.pending).strip()
        if text:
            self.blocks.append((self.block_tag, text))
        self.pending.clear()

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag in {"script", "style"} and self.hidden is None:
            self.hidden = tag
        if self.hidden is not None or tag not in _TEXT_BOUNDARIES:
            return
        self.parts.append(" ")
        if tag == "br" and self.block_tag == "li":
            self.pending.append(" ")
            return
        if self.block_tag == "li" and tag in _EXPLICIT_BLOCKS - {"li"}:
            self.pending.append(" ")
            return
        self._finish_block()
        if tag in _LIST_TAGS:
            self.list_depth += 1
        elif tag != "br":
            self.block_tag = tag

    def handle_endtag(self, tag: str) -> None:
        if tag == self.hidden:
            self.hidden = None
        if (
            self.hidden is not None
            or tag not in _TEXT_BOUNDARIES
            or tag == "br"
        ):
            return
        if self.block_tag == "li" and tag in _EXPLICIT_BLOCKS - {"li"}:
            self.parts.append(" ")
            self.pending.append(" ")
            return
        self.parts.append(" ")
        self._finish_block()
        self.block_tag = ""
        if tag in _LIST_TAGS and self.list_depth:
            self.list_depth -= 1
            if not self.list_depth:
                self.blocks.append(("list_end", ""))

    def handle_data(self, data: str) -> None:
        if self.hidden is None:
            self.parts.append(data)
            self.pending.append(data)

    def close(self) -> None:
        super().close()
        self._finish_block()


def extract_description_evidence(
    value: object,
) -> DescriptionSkillEvidence | None:
    """Classify tracked mentions in clearly labeled lists."""
    if not isinstance(value, str) or not value:
        return None
    parser = _DescriptionText()
    try:
        parser.feed(value)
        parser.close()
    except AssertionError:
        # HTMLParser rejects some malformed declarations.
        return None
    description = "".join(parser.parts)
    if not any(char.isalpha() for char in description):
        return None

    required: dict[str, str] = {}
    preferred: dict[str, str] = {}
    target: dict[str, str] | None = None
    heading = ""
    for tag, text in parser.blocks:
        if tag != "li":
            heading = " ".join(text.casefold().replace("-", " ").split())
            heading = heading.rstrip(":").strip()
            target = None
            if heading in _REQUIRED_HEADINGS:
                target = required
            elif heading in _PREFERRED_HEADINGS:
                target = preferred
        elif target is not None and not _AMBIGUOUS_ITEM.search(text):
            for skill in match_skill_labels(text):
                target.setdefault(skill, heading)
    for conflict in required.keys() & preferred.keys():
        del required[conflict]
        del preferred[conflict]
    return DescriptionSkillEvidence(
        match_skill_labels(description), required, preferred
    )


def extract_description_skills(value: object) -> tuple[str, ...] | None:
    """Return labels, or None when the API did not supply usable text."""
    evidence = extract_description_evidence(value)
    return evidence.skills if evidence else None


def match_skill_labels(text: str) -> tuple[str, ...]:
    """Match tracked technology names in plain text."""
    return tuple(skill_positions(text))


def skill_positions(text: str) -> dict[str, int]:
    """Locate the first mention of each tracked skill for review."""
    return {
        label: match.start()
        for label, pattern in _DESCRIPTION_PATTERNS.items()
        if (match := pattern.search(text))
    }
