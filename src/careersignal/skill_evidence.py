"""Extract a versioned vocabulary from untrusted Jobicy description HTML."""

import re
from html.parser import HTMLParser

DESCRIPTION_SKILL_VERSION = "jobicy.jobDescription/v2"

SKILL_TERMS = {
    "AWS": r"aws|amazon web services",
    "Azure": r"azure",
    "C#": r"c#",
    "C++": r"c[+][+]",
    "CI/CD": r"ci/cd",
    "Core Web Vitals": r"core web vitals",
    "CSS": r"css[23]?|cascading style sheets",
    "CSS Modules": r"css modules",
    "Cypress": r"cypress",
    "Databricks": r"databricks",
    "Docker": r"docker",
    "FastAPI": r"fastapi",
    "Flask": r"flask",
    "GCP": r"gcp|google cloud platform",
    "Git": r"git",
    "GraphQL": r"graphql|wpgraphql",
    "Haystack": r"haystack",
    "HTML": r"html5?",
    "Java": r"java",
    "JavaScript": r"javascript",
    "Jest": r"jest",
    "Kubernetes": r"kubernetes|k8s",
    "LangChain": r"langchain",
    "LangGraph": r"langgraph",
    "Matplotlib": r"matplotlib",
    ".NET": r"[.]net|dotnet",
    "Next.js": r"next[.]js|nextjs",
    "Node.js": r"node[.]js|nodejs",
    "NumPy": r"numpy",
    "ONNX": r"onnx",
    "pandas": r"pandas",
    "Playwright": r"playwright",
    "Pydantic": r"pydantic",
    "Python": r"python",
    "PyTorch": r"pytorch",
    "React": r"react[.]js|reactjs",
    "React Testing Library": r"react testing library",
    "REST APIs": r"rest(?:ful)?(?:\s+web)?\s+apis?",
    "Sass": r"sass|scss",
    "Server-side rendering": r"server[- ]side rendering|ssr",
    "SciPy": r"scipy",
    "Seaborn": r"seaborn",
    "Spark": r"apache spark|pyspark",
    "SQL": r"sql(?!\s+alchemy(?:$|[^a-zA-Z0-9_]))",
    "SQLAlchemy": r"sql\s*alchemy",
    "Static site generation": r"static (?:site )?generation|ssg",
    "Storybook": r"storybook",
    "TensorFlow": r"tensorflow",
    "TypeScript": r"typescript",
    "Vue": r"vue[.]js|vuejs",
    "WordPress": r"wordpress",
}

_DESCRIPTION_ALIASES = {"React": r"|(?-i:React)(?!\s+to\b)"}

_DESCRIPTION_PATTERNS = {
    label: re.compile(
        rf"(?<!\w)(?:{terms}{_DESCRIPTION_ALIASES.get(label, '')})(?!\w)",
        re.IGNORECASE,
    )
    for label, terms in SKILL_TERMS.items()
}


class _DescriptionText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden: str | None = None

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag in {"script", "style"} and self.hidden is None:
            self.hidden = tag

    def handle_endtag(self, tag: str) -> None:
        if tag == self.hidden:
            self.hidden = None

    def handle_data(self, data: str) -> None:
        if self.hidden is None:
            self.parts.append(data)


def extract_description_skills(value: object) -> tuple[str, ...] | None:
    """Return labels, or None when the API did not supply usable text."""
    if not isinstance(value, str) or not value:
        return None
    parser = _DescriptionText()
    try:
        parser.feed(value)
        parser.close()
    except AssertionError:
        # HTMLParser rejects some malformed declarations.
        return None
    description = " ".join(parser.parts)
    if not any(char.isalpha() for char in description):
        return None
    return tuple(
        label
        for label, pattern in _DESCRIPTION_PATTERNS.items()
        if pattern.search(description)
    )
