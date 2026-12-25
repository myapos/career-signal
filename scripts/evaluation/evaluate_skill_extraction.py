"""Evaluate description skill extraction against locally labeled JSONL."""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from careersignal.skill_evidence import (
    DESCRIPTION_SKILL_VERSION,
    SKILL_TERMS,
    extract_description_skills,
)


@dataclass(frozen=True)
class LabeledExample:
    example_id: str
    description: str
    expected_skills: frozenset[str]
    source: str


def load_examples(stream: TextIO) -> list[LabeledExample]:
    examples: list[LabeledExample] = []
    seen_ids: set[str] = set()
    for line_number, line in enumerate(stream, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid JSON on line {line_number}: {error.msg}"
            ) from error
        if not isinstance(record, dict):
            raise ValueError(f"Expected a JSON object on line {line_number}")

        example_id = record.get("id")
        description = record.get("description")
        expected = record.get("expected_skills")
        source = record.get("source", "unspecified")
        if not isinstance(example_id, str) or not example_id.strip():
            raise ValueError(f"Missing non-empty id on line {line_number}")
        if example_id in seen_ids:
            raise ValueError(f"Duplicate id on line {line_number}")
        if not isinstance(description, str) or not description.strip():
            raise ValueError(
                f"Missing non-empty description on line {line_number}"
            )
        if not isinstance(expected, list) or any(
            not isinstance(skill, str) for skill in expected
        ):
            raise ValueError(
                f"expected_skills must be a string list on line {line_number}"
            )
        if not isinstance(source, str) or not source.strip():
            raise ValueError(f"Invalid source on line {line_number}")

        expected_set = set(expected)
        unknown = expected_set - SKILL_TERMS.keys()
        if unknown:
            raise ValueError(
                f"Unknown skill labels on line {line_number}: "
                f"{', '.join(sorted(unknown))}"
            )
        if len(expected_set) != len(expected):
            raise ValueError(f"Duplicate skill label on line {line_number}")

        seen_ids.add(example_id)
        examples.append(
            LabeledExample(
                example_id=example_id,
                description=description,
                expected_skills=frozenset(expected_set),
                source=source.strip(),
            )
        )
    if not examples:
        raise ValueError("Dataset contains no labeled examples")
    return examples


def _metrics(
    *,
    examples: int,
    exact_matches: int,
    true_positive: int,
    false_positive: int,
    false_negative: int,
    unusable_descriptions: int,
) -> dict[str, int | float | None]:
    scores = _precision_recall_f1(
        true_positive=true_positive,
        false_positive=false_positive,
        false_negative=false_negative,
    )
    return {
        "examples": examples,
        "exact_matches": exact_matches,
        "exact_match_rate": exact_matches / examples,
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        **scores,
        "unusable_descriptions": unusable_descriptions,
    }


def _precision_recall_f1(
    *,
    true_positive: int,
    false_positive: int,
    false_negative: int,
) -> dict[str, float | None]:
    precision_denominator = true_positive + false_positive
    recall_denominator = true_positive + false_negative
    f1_denominator = 2 * true_positive + false_positive + false_negative
    return {
        "precision": (
            true_positive / precision_denominator
            if precision_denominator
            else None
        ),
        "recall": (
            true_positive / recall_denominator if recall_denominator else None
        ),
        "f1": (2 * true_positive / f1_denominator if f1_denominator else None),
    }


def evaluate_examples(examples: list[LabeledExample]) -> dict[str, object]:
    if not examples:
        raise ValueError("Dataset contains no labeled examples")

    counts_by_source: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "examples": 0,
            "exact_matches": 0,
            "true_positive": 0,
            "false_positive": 0,
            "false_negative": 0,
            "unusable_descriptions": 0,
        }
    )
    counts_by_skill: dict[str, dict[str, int]] = defaultdict(
        lambda: {"true_positive": 0, "false_positive": 0, "false_negative": 0}
    )
    overall = {
        "examples": 0,
        "exact_matches": 0,
        "true_positive": 0,
        "false_positive": 0,
        "false_negative": 0,
        "unusable_descriptions": 0,
    }
    mismatches: list[dict[str, object]] = []

    for example in examples:
        extracted = extract_description_skills(example.description)
        predicted = set(extracted or ())
        expected = set(example.expected_skills)
        true_positive = predicted & expected
        false_positive = predicted - expected
        false_negative = expected - predicted
        exact = predicted == expected
        unusable = extracted is None
        current = counts_by_source[example.source]
        for counts in (overall, current):
            counts["examples"] += 1
            counts["exact_matches"] += int(exact)
            counts["true_positive"] += len(true_positive)
            counts["false_positive"] += len(false_positive)
            counts["false_negative"] += len(false_negative)
            counts["unusable_descriptions"] += int(unusable)
        for skill in predicted | expected:
            skill_counts = counts_by_skill[skill]
            skill_counts["true_positive"] += int(skill in true_positive)
            skill_counts["false_positive"] += int(skill in false_positive)
            skill_counts["false_negative"] += int(skill in false_negative)
        if not exact:
            mismatches.append(
                {
                    "id": example.example_id,
                    "source": example.source,
                    "missing": sorted(false_negative),
                    "unexpected": sorted(false_positive),
                }
            )

    overall_report = _metrics(**overall)
    source_reports = {
        source: _metrics(**counts)
        for source, counts in sorted(counts_by_source.items())
    }
    skill_reports = {
        skill: {
            "support": counts["true_positive"] + counts["false_negative"],
            **_precision_recall_f1(
                true_positive=counts["true_positive"],
                false_positive=counts["false_positive"],
                false_negative=counts["false_negative"],
            ),
        }
        for skill, counts in sorted(counts_by_skill.items())
    }
    return {
        "skill_vocabulary_version": DESCRIPTION_SKILL_VERSION,
        "overall": overall_report,
        "by_source": source_reports,
        "per_skill": skill_reports,
        "mismatches": mismatches,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Score local skill extraction against human-labeled JSONL. "
            "Descriptions and labels are never sent to a provider."
        )
    )
    parser.add_argument(
        "dataset",
        type=Path,
        help="path to a locally stored, rights-cleared JSONL dataset",
    )
    args = parser.parse_args()
    try:
        with args.dataset.open(encoding="utf-8") as stream:
            examples = load_examples(stream)
        report = evaluate_examples(examples)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
