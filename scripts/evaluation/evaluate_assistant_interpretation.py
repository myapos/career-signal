"""Opt-in live evaluation of natural-language assistant filter mapping."""

import argparse
import json
import os
from pathlib import Path

import httpx
from pydantic import BaseModel

from careersignal.assistant_search import AssistantSearchFilters
from careersignal.llm_gateway import (
    CloudflareSettings,
    GenerationUnavailable,
    OpenRouterSettings,
    plan_job_search,
)

CASES_PATH = Path(__file__).with_name("assistant_interpretation_cases.json")


class EvaluationCase(BaseModel):
    id: str
    questions: list[str]
    expected: AssistantSearchFilters


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Send synthetic assistant queries to the configured cloud model "
            "and compare its structured filters with the golden cases."
        )
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="explicitly approve sending these synthetic cases to the model",
    )
    args = parser.parse_args()
    if not args.live:
        parser.error("pass --live to explicitly approve cloud requests")

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    cloudflare_settings = CloudflareSettings(
        account_id=os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip(),
        api_token=os.getenv("CLOUDFLARE_API_TOKEN", "").strip(),
        free_plan_confirmed=(
            os.getenv(
                "CAREERSIGNAL_CLOUDFLARE_FREE_PLAN_CONFIRMED", ""
            ).casefold()
            == "true"
        ),
    )
    if not api_key and not cloudflare_settings.enabled:
        parser.error("configure Cloudflare Workers AI or OpenRouter first")

    raw_cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    cases = [EvaluationCase.model_validate(case) for case in raw_cases]
    settings = OpenRouterSettings(
        api_key=api_key,
        model=os.getenv("CAREERSIGNAL_OPENROUTER_MODEL", "").strip(),
        cloud_enabled=bool(api_key),
    )
    compared = 0
    correct = 0
    passed_cases = 0
    failed = False
    with httpx.Client(follow_redirects=False, timeout=30) as client:
        for case in cases:
            try:
                result = plan_job_search(
                    settings,
                    case.questions,
                    client=client,
                    cloudflare_settings=cloudflare_settings,
                    cloud_approved=True,
                )
            except GenerationUnavailable as error:
                print(f"{case.id}: provider unavailable ({error})")
                failed = True
                continue
            actual = AssistantSearchFilters.model_validate_json(
                result.arguments
            )
            expected_fields = case.expected.model_dump()
            actual_fields = actual.model_dump()
            differences = {
                field: (expected_fields[field], actual_fields[field])
                for field in expected_fields
                if expected_fields[field] != actual_fields[field]
            }
            compared += len(expected_fields)
            correct += len(expected_fields) - len(differences)
            outcome = "PASS" if not differences else "MISMATCH"
            print(f"{case.id}: {outcome} ({result.provider}/{result.model})")
            passed_cases += int(not differences)
            for field, (expected, received) in differences.items():
                print(
                    f"  {field}: expected {expected!r}; received {received!r}"
                )
            failed = failed or bool(differences)

    print(
        f"Exact case accuracy: {passed_cases}/{len(cases)} "
        f"({passed_cases / len(cases):.0%})"
    )
    if compared:
        print(
            f"Exact field accuracy: {correct}/{compared} "
            f"({correct / compared:.0%})"
        )
    else:
        print("No model responses were available to score.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
