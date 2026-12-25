import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "evaluation"
    / "evaluate_skill_extraction.py"
)


def test_evaluation_reports_skill_scores_without_description_text(
    tmp_path: Path,
) -> None:
    dataset = tmp_path / "labels.jsonl"
    dataset.write_text(
        '{"id":"job-001","source":"fixture-a",'
        '"description":"<p>Python and SQL</p>",'
        '"expected_skills":["Python"]}\n'
        '{"id":"job-002","source":"fixture-a",'
        '"description":"React to customer alerts",'
        '"expected_skills":[]}\n'
        '{"id":"job-003","source":"fixture-b",'
        '"description":"<p>React.js</p>",'
        '"expected_skills":["React"]}\n',
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(dataset)],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)

    assert report["overall"] == {
        "examples": 3,
        "exact_matches": 2,
        "exact_match_rate": 2 / 3,
        "true_positive": 2,
        "false_positive": 1,
        "false_negative": 0,
        "precision": 2 / 3,
        "recall": 1.0,
        "f1": 0.8,
        "unusable_descriptions": 0,
    }
    assert report["per_skill"] == {
        "Python": {
            "support": 1,
            "precision": 1.0,
            "recall": 1.0,
            "f1": 1.0,
        },
        "React": {
            "support": 1,
            "precision": 1.0,
            "recall": 1.0,
            "f1": 1.0,
        },
        "SQL": {
            "support": 0,
            "precision": 0.0,
            "recall": None,
            "f1": 0.0,
        },
    }
    assert report["by_source"]["fixture-a"]["examples"] == 2
    assert report["mismatches"] == [
        {
            "id": "job-001",
            "source": "fixture-a",
            "missing": [],
            "unexpected": ["SQL"],
        }
    ]
    assert "Python and SQL" not in result.stdout


def test_evaluation_rejects_unknown_skill_labels(tmp_path: Path) -> None:
    dataset = tmp_path / "bad-labels.jsonl"
    dataset.write_text(
        '{"id":"job-001","description":"Python",'
        '"expected_skills":["Unknown skill"]}\n',
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(dataset)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "Unknown skill labels on line 1" in result.stderr
    assert "Python" not in result.stderr
