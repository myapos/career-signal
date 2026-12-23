"""Verify skill mentions in fictional provider descriptions."""

from careersignal.skill_evidence import extract_description_skills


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
