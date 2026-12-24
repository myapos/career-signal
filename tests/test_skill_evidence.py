"""Verify skill mentions in fictional provider descriptions."""

import pytest

from careersignal.candidate_skill_catalog import CANDIDATE_SKILL_CATALOG
from careersignal.skill_evidence import (
    SKILL_TERMS,
    extract_description_evidence,
    extract_description_skills,
)


def test_extract_frontend_skills_from_description() -> None:
    """Recognize framework names, aliases, and common frontend tooling."""
    skills = extract_description_skills(
        "<p>Use <strong>React</strong>, Next.js and TypeScript.</p>"
        "<p>Build with HTML5, CSS Modules and SCSS. Integrate GraphQL "
        "and RESTful APIs. Use SSR and static generation.</p>"
        "<p>Test with Jest, React Testing Library, Playwright and Cypress. "
        "Use Git and CI/CD. Review Core Web Vitals.</p>"
        "<p>Storybook and WPGraphQL for WordPress are helpful.</p>"
    )
    assert skills is not None
    assert set(skills) == {
        "CI/CD",
        "CSS",
        "CSS Modules",
        "Core Web Vitals",
        "Cypress",
        "Git",
        "GraphQL",
        "HTML",
        "Jest",
        "Next.js",
        "Playwright",
        "REST APIs",
        "React",
        "React Testing Library",
        "Sass",
        "Server-side rendering",
        "Static site generation",
        "Storybook",
        "TypeScript",
        "WordPress",
    }


def test_ignore_ordinary_react_usage() -> None:
    """Avoid counting the ordinary verb as a framework mention."""
    assert (
        extract_description_skills(
            "<p>React to alerts and react quickly to changes.</p>"
        )
        == ()
    )


def test_classify_explicit_sections_conservatively() -> None:
    """Keep distinct source headings and avoid classifying ambiguous items."""
    evidence = extract_description_evidence(
        "<p><strong>Required qualifications:</strong></p>"
        "<ul><li>Python and SQL</li><li>AWS or GCP</li>"
        "<li>Docker is optional</li><li>Experience with Azure</li></ul>"
        "<h3>Nice-to-haves</h3>"
        "<ul><li>PyTorch</li><li>Azure</li></ul>"
        "<h3>Our technology stack</h3><ul><li>TypeScript</li></ul>"
        "<script>Java</script>"
    )
    assert evidence is not None
    assert evidence.required == {
        "Python": "required qualifications",
        "SQL": "required qualifications",
    }
    assert evidence.preferred == {"PyTorch": "nice to haves"}
    assert {"AWS", "GCP", "Azure", "Docker", "TypeScript"} <= set(
        evidence.skills
    )
    assert "Java" not in evidence.skills


def test_priorities_stop_at_the_end_of_the_labeled_list() -> None:
    """An adjacent unlabelled list is not part of the requirements."""
    evidence = extract_description_evidence(
        "<h2>Requirements</h2><ul><li>Python</li></ul><ul><li>Docker</li></ul>"
    )
    assert evidence is not None
    assert evidence.required == {"Python": "requirements"}
    assert set(evidence.skills) == {"Python", "Docker"}


def test_inline_markup_preserves_skill_and_heading_text() -> None:
    """Match words interrupted by markup while keeping block boundaries."""
    evidence = extract_description_evidence(
        "<h2>Require<strong>ments</strong></h2>"
        "<ul><li><strong>Type</strong>Script</li></ul>"
        "<p>Node.</p><p>js</p>"
    )
    assert evidence is not None
    assert evidence.required == {"TypeScript": "requirements"}
    assert evidence.skills == ("TypeScript",)


def test_nested_paragraphs_preserve_list_item_classification() -> None:
    """Block markup inside a list item does not detach it from its heading."""
    evidence = extract_description_evidence(
        "<h2>Requirements</h2>"
        "<ul><li><p>Python</p></li><li><div>Docker</div></li></ul>"
    )
    assert evidence is not None
    assert evidence.required == {
        "Python": "requirements",
        "Docker": "requirements",
    }


def test_line_break_inside_list_item_preserves_alternatives() -> None:
    """A visual line break does not split a qualification into two claims."""
    evidence = extract_description_evidence(
        "<h2>Requirements</h2><ul><li>Python<br/>or Java</li>"
        "<li>Docker</li></ul>"
    )
    assert evidence is not None
    assert evidence.required == {"Docker": "requirements"}
    assert set(evidence.skills) == {"Python", "Java", "Docker"}


@pytest.mark.parametrize(
    ("description", "mentions"),
    [
        (
            "<p>Provision Kubernetes with Terraform and Ansible. "
            "Maintain GitHub Actions and Jenkins pipelines.</p>",
            {
                "Kubernetes",
                "Terraform",
                "Ansible",
                "GitHub Actions",
                "Jenkins",
            },
        ),
        (
            "<p>Build Apache Airflow DAGs and dbt models on Postgres. "
            "Ingest events from Apache Kafka.</p>",
            {"Airflow", "dbt", "PostgreSQL", "Kafka"},
        ),
        (
            "<p>Build Django APIs with Redis. Query Elasticsearch and MySQL. "
            "Migrate records from MongoDB.</p>",
            {"Django", "Redis", "Elasticsearch", "MySQL", "MongoDB"},
        ),
        (
            "<p>Migrate AngularJS components to Angular with TypeScript. "
            "Maintain tests in Vitest and Playwright.</p>",
            {"Angular", "TypeScript", "Vitest", "Playwright"},
        ),
        (
            "<p>Develop ASP.NET Core services and Spring Boot jobs.</p>",
            {"ASP.NET", "Spring Boot"},
        ),
        (
            "<p>Use accessibility and a11y standards. Work in Agile teams "
            "with Scrum, and contribute technical writing.</p>",
            {"Accessibility", "Agile", "Scrum", "Technical writing"},
        ),
        (
            "<p>Use Bash on Linux. Prepare business analysis in Excel. "
            "Design workflows in Figma.</p>",
            {"Bash", "Linux", "Business analysis", "Excel", "Figma"},
        ),
        (
            "<p>Build Go services with Kotlin and PHP. Use Power BI and "
            "PowerShell. Apply product management and project management. "
            "Explore R programming, Ruby, Rust, Scala, Snowflake, Swift, "
            "Tableau, and UX research.</p>",
            {
                "Go",
                "Kotlin",
                "PHP",
                "Power BI",
                "PowerShell",
                "Product management",
                "Project management",
                "R",
                "Ruby",
                "Rust",
                "Scala",
                "Snowflake",
                "Swift",
                "Tableau",
                "UX research",
            },
        ),
        (
            "<p>Build dashboards in Grafana and alerts in Prometheus.</p>",
            {"Grafana", "Prometheus"},
        ),
        (
            "<p>Go to market quickly. Review R and agilely deliver "
            "excellent work on bashful users.</p>",
            set(),
        ),
        (
            "<p>Improve airflow around the server racks. "
            "We work across angular surfaces and react to incidents.</p>",
            set(),
        ),
        (
            "<p>Evaluate airflow optimization. "
            "Monitor the redistributor service and normalize postgresqlish "
            "identifiers. The dashboard describes spring boot camps.</p>",
            set(),
        ),
    ],
)
def test_versioned_vocabulary_on_labeled_descriptions(
    description: str, mentions: set[str]
) -> None:
    """Compare detected skills against labeled fictional examples."""
    skills = extract_description_skills(description)
    assert skills is not None
    assert set(skills) == mentions


def test_candidate_catalog_has_description_evidence() -> None:
    assert set(CANDIDATE_SKILL_CATALOG) <= set(SKILL_TERMS)
