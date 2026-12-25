"""Exercise the free-model and data policy without network access."""

import json
import logging

import httpx
import pytest

from careersignal.llm_gateway import (
    CLOUDFLARE_MODEL,
    CloudflareSettings,
    GenerationUnavailable,
    OpenRouterSettings,
    generate,
    plan_job_search,
)

MODEL = "example/model:free"


def test_generation_checks_catalog_and_returns_usage() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "pricing": {
                                "prompt": "0",
                                "completion": "0",
                                "request": "0",
                            },
                        }
                    ]
                },
            )
        assert request.headers["authorization"] == "Bearer test-key"
        body = json.loads(request.content)
        assert body["provider"]["max_price"]["completion"] == 0
        return httpx.Response(
            200,
            json={
                "model": MODEL,
                "choices": [{"message": {"content": "Hello"}}],
                "usage": {"prompt_tokens": 5, "other": 10},
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = generate(
            OpenRouterSettings("test-key", MODEL, cloud_enabled=True),
            [{"role": "user", "content": "Hello"}],
            data_class="job_search",
            client=client,
        )
    assert result.content == "Hello"
    assert result.usage == {"prompt_tokens": 5}


def test_policy_rejects_personal_data_before_network() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Network must not be used")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match="not enabled"):
            generate(
                OpenRouterSettings("test-key", MODEL, cloud_enabled=True),
                [],
                data_class="personal",
                client=client,
            )


@pytest.mark.parametrize("price", ["1", None, "invalid"])
def test_generation_rejects_unverified_prices(price: object) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": MODEL,
                        "pricing": {
                            "prompt": price,
                            "completion": "0",
                            "request": "0",
                        },
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match="not verified free"):
            generate(
                OpenRouterSettings("test-key", MODEL, cloud_enabled=True),
                [],
                data_class="job_search",
                client=client,
            )


def test_provider_failure_has_safe_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="sensitive provider details")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(
            GenerationUnavailable, match="provider is unavailable"
        ):
            generate(
                OpenRouterSettings("test-key", MODEL, cloud_enabled=True),
                [],
                data_class="job_search",
                client=client,
            )


@pytest.mark.parametrize("configured_model", ["", "openrouter/free"])
def test_tool_planning_checks_capability_and_requests_one_tool(
    configured_model: str,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": "example/paid:free",
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {
                                "prompt": "1",
                                "completion": "0",
                                "request": "0",
                            },
                        },
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {
                                "prompt": "0",
                                "completion": "0",
                            },
                        },
                    ]
                },
            )
        body = json.loads(request.content)
        assert body["model"] == "openrouter/free"
        assert body["provider"]["require_parameters"] is True
        assert body["provider"]["max_price"]["request"] == 0
        assert body["tool_choice"]["function"]["name"] == "search_jobs"
        assert "chat_template_kwargs" not in body
        properties = body["tools"][0]["function"]["parameters"]["properties"]
        assert set(body["tools"][0]["function"]["parameters"]["required"]) == (
            set(properties)
        )
        assert "applicant region" in properties["eligibility"]["description"]
        assert "physical" in properties["location"]["description"].casefold()
        assert "not the employer's" in properties["location"]["description"]
        assert properties["role_search"]["type"] == "boolean"
        assert (
            "specific job title or role family"
            in (properties["role_search"]["description"])
        )
        assert (
            "not a job title or role family"
            in (properties["skill"]["description"])
        )
        assert (
            "counting matching listings is supported"
            in (properties["unsupported"]["description"])
        )
        assert (
            "role_search"
            in body["tools"][0]["function"]["parameters"]["required"]
        )
        assert (
            "location means the listing's recorded physical location"
            in (body["messages"][0]["content"])
        )
        assert (
            "Interpret the user's wording semantically"
            in body["messages"][0]["content"]
        )
        assert "Set role_search true" in body["messages"][0]["content"]
        assert "Python jobs" in body["messages"][0]["content"]
        assert (
            "visa sponsorship does not request a role"
            in (body["messages"][0]["content"])
        )
        assert "frontend engineering jobs" in body["messages"][0]["content"]
        assert (
            "never carry over prior skills, role families, locations"
            in body["messages"][0]["content"]
        )
        assert (
            "Do not put counting or 'how many' in unsupported"
            in (body["messages"][0]["content"])
        )
        assert body["messages"][-1] == {
            "role": "user",
            "content": "I want to work from Greece to Spain. Find remote jobs",
        }
        assert (
            "Employer-country filtering is unsupported"
            in body["messages"][0]["content"]
        )
        assert "jobs listed in France" in body["messages"][0]["content"]
        return httpx.Response(
            200,
            json={
                "model": MODEL,
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "search_jobs",
                                        "arguments": '{"skill":"Python"}',
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = plan_job_search(
            OpenRouterSettings(
                "test-key", configured_model, cloud_enabled=True
            ),
            ["I want to work from Greece to Spain. Find remote jobs"],
            client=client,
        )
    assert result.arguments == '{"skill":"Python"}'
    assert result.model == MODEL


@pytest.mark.parametrize(
    ("configured_model", "returned_model"),
    [
        ("", "example/paid:free"),
        ("", "example/unknown:free"),
        ("", "example/paid"),
        (MODEL, "example/other:free"),
    ],
)
def test_rejects_unverified_or_unexpected_routed_model(
    configured_model: str, returned_model: str
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": model,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": price, "completion": "0"},
                        }
                        for model, price in (
                            (MODEL, "0"),
                            ("example/other:free", "0"),
                            ("example/paid:free", "1"),
                        )
                    ]
                },
            )
        body = json.loads(request.content)
        assert body["provider"]["max_price"] == {
            "prompt": 0,
            "completion": 0,
            "request": 0,
        }
        return httpx.Response(200, json={"model": returned_model})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match="invalid response"):
            plan_job_search(
                OpenRouterSettings(
                    "test-key", configured_model, cloud_enabled=True
                ),
                ["jobs"],
                client=client,
            )


@pytest.mark.parametrize("request_price", ["1", None, "invalid"])
def test_tool_planning_rejects_nonzero_or_invalid_request_price(
    request_price: object,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "id": MODEL,
                        "supported_parameters": ["tools", "tool_choice"],
                        "pricing": {
                            "prompt": "0",
                            "completion": "0",
                            "request": request_price,
                        },
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match="No eligible"):
            plan_job_search(
                OpenRouterSettings("test-key", MODEL, cloud_enabled=True),
                ["jobs"],
                client=client,
            )


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (401, "rejected the API key"),
        (403, "account settings"),
        (402, "account limits"),
        (429, "rate-limited"),
    ],
)
def test_tool_planning_reports_safe_provider_errors(
    status: int,
    message: str,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, text="sensitive provider details")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match=message) as error:
            plan_job_search(
                OpenRouterSettings("test-key", MODEL, cloud_enabled=True),
                ["jobs"],
                client=client,
            )
    assert "sensitive" not in str(error.value)


@pytest.mark.parametrize(
    ("source", "retry_after", "pinned", "should_fallback"),
    [
        ("upstream_provider_shared_pool", None, False, True),
        ("upstream_provider_shared_pool", "30", False, False),
        ("upstream_provider_shared_pool", None, True, False),
        ("openrouter_free_tier_per_minute", None, False, False),
        (None, None, False, False),
    ],
)
def test_model_fallback_is_bounded_and_only_for_upstream_limits(
    source: str | None,
    retry_after: str | None,
    pinned: bool,
    should_fallback: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "careersignal.llm_gateway.random.shuffle", lambda _: None
    )
    attempts: list[str] = []
    models = ["example/a:free", "example/b:free"]

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": model,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                        for model in models
                    ]
                },
            )
        body = json.loads(request.content)
        model = body["model"]
        attempts.append(model)
        assert body["provider"]["max_price"] == {
            "prompt": 0,
            "completion": 0,
            "request": 0,
        }
        if len(attempts) == 1:
            headers = {"Retry-After": retry_after} if retry_after else {}
            return httpx.Response(
                429,
                headers=headers,
                json={
                    "error": {"metadata": {"limit_source": source}},
                },
            )
        return httpx.Response(
            200,
            json={
                "model": model,
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "search_jobs",
                                        "arguments": "{}",
                                    }
                                }
                            ]
                        },
                    }
                ],
            },
        )

    settings = OpenRouterSettings(
        "test-key",
        models[0] if pinned else "",
        cloud_enabled=True,
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        if should_fallback:
            result = plan_job_search(settings, ["jobs"], client=client)
            assert result.model == models[0]
            assert result.fallback_reason
        else:
            with pytest.raises(GenerationUnavailable):
                plan_job_search(settings, ["jobs"], client=client)
    assert attempts == (
        ["openrouter/free", models[0]]
        if should_fallback
        else [models[0] if pinned else "openrouter/free"]
    )


@pytest.mark.parametrize(
    ("pinned", "retry_after", "second_status", "expected_attempts"),
    [
        (False, None, 200, 2),
        (False, None, 404, 2),
        (True, None, 200, 1),
        (False, "30", 200, 1),
    ],
)
def test_unavailable_model_fallback_is_bounded(
    monkeypatch: pytest.MonkeyPatch,
    pinned: bool,
    retry_after: str | None,
    second_status: int,
    expected_attempts: int,
) -> None:
    monkeypatch.setattr(
        "careersignal.llm_gateway.random.shuffle", lambda _: None
    )
    models = ["example/a:free", "example/b:free", "example/c:free"]
    attempts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": model,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                        for model in models
                    ]
                },
            )
        body = json.loads(request.content)
        attempts.append(body["model"])
        assert body["provider"]["max_price"] == {
            "prompt": 0,
            "completion": 0,
            "request": 0,
        }
        if len(attempts) == 1 or second_status != 200:
            headers = {"Retry-After": retry_after} if retry_after else {}
            return httpx.Response(404, headers=headers)
        return httpx.Response(
            200,
            json={
                "model": body["model"],
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "search_jobs",
                                        "arguments": "{}",
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    settings = OpenRouterSettings(
        "test-key", models[0] if pinned else "", cloud_enabled=True
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        if expected_attempts == 2 and second_status == 200:
            result = plan_job_search(settings, ["jobs"], client=client)
            assert result.model == models[0]
            assert (
                result.fallback_reason
                == "The first free model was unavailable."
            )
        else:
            with pytest.raises(GenerationUnavailable, match="unavailable"):
                plan_job_search(settings, ["jobs"], client=client)
    assert attempts == (
        [models[0]]
        if pinned
        else ["openrouter/free", models[0]][:expected_attempts]
    )


def test_catalog_404_is_not_reported_as_model_unavailability() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(
            GenerationUnavailable, match="catalog is unavailable"
        ):
            plan_job_search(
                OpenRouterSettings("test-key", "", cloud_enabled=True),
                ["jobs"],
                client=client,
            )


def test_automatic_selection_uses_router_and_reports_selected_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    models = ["example/a:free", "example/b:free", "example/c:free"]
    attempts: list[str] = []
    selections = iter([models, list(reversed(models))])

    def select(items: list[str]) -> None:
        items[:] = next(selections)

    monkeypatch.setattr("careersignal.llm_gateway.random.shuffle", select)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": model,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                        for model in models
                    ]
                },
            )
        model = json.loads(request.content)["model"]
        attempts.append(model)
        if len(attempts) == 1:
            return httpx.Response(
                429,
                headers={"Retry-After": "30"},
                json={
                    "error": {
                        "metadata": {
                            "limit_source": "upstream_provider_shared_pool",
                        }
                    }
                },
            )
        return httpx.Response(
            200,
            json={
                "model": models[2],
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "search_jobs",
                                        "arguments": "{}",
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        settings = OpenRouterSettings("test-key", "", cloud_enabled=True)
        with pytest.raises(GenerationUnavailable, match="free model is busy"):
            plan_job_search(settings, ["jobs"], client=client)
        assert attempts == ["openrouter/free"]
        result = plan_job_search(settings, ["jobs"], client=client)
    assert result.model == models[2]
    assert attempts == ["openrouter/free", "openrouter/free"]


def test_configured_cloudflare_is_the_primary_provider() -> None:
    requests: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.host)
        assert request.url.host == "api.cloudflare.com"
        assert request.url.path == (
            "/client/v4/accounts/test-account/ai/v1/chat/completions"
        )
        assert request.headers["authorization"] == "Bearer cf-test-token"
        body = json.loads(request.content)
        assert body["model"] == CLOUDFLARE_MODEL
        assert body["tools"][0]["function"]["name"] == "search_jobs"
        assert body["tool_choice"] == "required"
        assert body["parallel_tool_calls"] is False
        assert body["chat_template_kwargs"] == {"enable_thinking": False}
        parameters = body["tools"][0]["function"]["parameters"]
        assert set(parameters["required"]) == set(parameters["properties"])
        assert "provider" not in body
        return httpx.Response(
            200,
            json={
                "model": CLOUDFLARE_MODEL,
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "search_jobs",
                                        "arguments": '{"skill":"Python"}',
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = plan_job_search(
            OpenRouterSettings("or-test-key", "", cloud_enabled=True),
            ["remote Python jobs"],
            client=client,
            cloudflare_settings=CloudflareSettings(
                "test-account", "cf-test-token", free_plan_confirmed=True
            ),
            cloud_approved=True,
        )

    assert result.arguments == '{"skill":"Python"}'
    assert result.model == CLOUDFLARE_MODEL
    assert result.provider == "cloudflare_workers_ai"
    assert result.fallback_reason is None
    assert requests == ["api.cloudflare.com"]


def test_cloudflare_title_matching_sends_only_candidates_with_consent() -> (
    None
):
    requests: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests.append(body)
        assert body["tools"][0]["function"]["name"] == "select_job_titles"
        assert body["tool_choice"] == "required"
        assert body["max_tokens"] == 1600
        assert "untrusted data" in body["messages"][0]["content"]
        assert json.loads(body["messages"][-1]["content"]) == [
            {"id": 0, "title": "senior fullstack engineer"}
        ]
        return httpx.Response(
            200,
            json={
                "model": CLOUDFLARE_MODEL,
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "select_job_titles",
                                        "arguments": '{"selected":[0]}',
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        settings = OpenRouterSettings("or-test-key", "", cloud_enabled=True)
        cloudflare = CloudflareSettings(
            "test-account", "cf-test-token", free_plan_confirmed=True
        )
        with pytest.raises(GenerationUnavailable, match="requires consent"):
            plan_job_search(
                settings,
                ["React developers"],
                client=client,
                cloudflare_settings=cloudflare,
                titles=["senior fullstack engineer"],
            )
        assert requests == []
        result = plan_job_search(
            settings,
            ["React developers"],
            client=client,
            cloudflare_settings=cloudflare,
            cloud_approved=True,
            titles=["senior fullstack engineer"],
        )
    assert result.arguments == '{"selected":[0]}'
    assert len(requests) == 1


def test_title_matching_rejects_truncated_tool_result() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": CLOUDFLARE_MODEL,
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "select_job_titles",
                                        "arguments": '{"selected":[0]}',
                                    }
                                }
                            ]
                        },
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable):
            plan_job_search(
                OpenRouterSettings("", "", cloud_enabled=False),
                ["engineer"],
                client=client,
                cloudflare_settings=CloudflareSettings(
                    "account", "token", free_plan_confirmed=True
                ),
                cloud_approved=True,
                titles=["engineer"],
            )


def test_title_matching_uses_openrouter_backup_after_cloudflare_limit() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.cloudflare.com":
            return httpx.Response(429)
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        body = json.loads(request.content)
        assert body["tools"][0]["function"]["name"] == "select_job_titles"
        assert json.loads(body["messages"][-1]["content"])[0]["title"] == (
            "senior fullstack engineer"
        )
        return httpx.Response(
            200,
            json={
                "model": MODEL,
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "select_job_titles",
                                        "arguments": '{"selected":[0]}',
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = plan_job_search(
            OpenRouterSettings("or-test-key", "", cloud_enabled=True),
            ["React developers"],
            client=client,
            cloudflare_settings=CloudflareSettings(
                "test-account", "cf-test-token", free_plan_confirmed=True
            ),
            cloud_approved=True,
            titles=["senior fullstack engineer"],
        )
    assert result.arguments == '{"selected":[0]}'
    assert result.provider == "openrouter"
    assert "rate-limited" in (result.fallback_reason or "")


def test_cloudflare_rate_limit_uses_openrouter_backup() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.cloudflare.com":
            return httpx.Response(429, text="private rate-limit detail")
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        assert request.url.host == "openrouter.ai"
        return httpx.Response(
            200,
            json={
                "model": MODEL,
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "search_jobs",
                                        "arguments": '{"skill":"Python"}',
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = plan_job_search(
            OpenRouterSettings("or-test-key", "", cloud_enabled=True),
            ["remote Python jobs"],
            client=client,
            cloudflare_settings=CloudflareSettings(
                "test-account", "cf-test-token", free_plan_confirmed=True
            ),
            cloud_approved=True,
        )

    assert result.provider == "openrouter"
    assert result.model == MODEL
    assert result.arguments == '{"skill":"Python"}'
    assert "Cloudflare Workers AI was rate-limited" in (
        result.fallback_reason or ""
    )
    assert hosts == ["api.cloudflare.com", "openrouter.ai", "openrouter.ai"]


@pytest.mark.parametrize(
    ("cloud_approved", "free_plan_confirmed", "cloudflare_called"),
    [
        (False, True, False),
        (True, False, False),
    ],
)
def test_cloudflare_fallback_requires_consent_and_free_plan_confirmation(
    cloud_approved: bool,
    free_plan_confirmed: bool,
    cloudflare_called: bool,
) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        if request.url.host == "openrouter.ai":
            return httpx.Response(
                429,
                json={
                    "error": {
                        "metadata": {
                            "limit_source": "openrouter_free_tier_daily",
                        }
                    }
                },
            )
        raise AssertionError("Cloudflare request was not authorized")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match="rate[- ]limit"):
            plan_job_search(
                OpenRouterSettings("or-test-key", "", cloud_enabled=True),
                ["jobs"],
                client=client,
                cloudflare_settings=CloudflareSettings(
                    "test-account",
                    "cf-test-token",
                    free_plan_confirmed=free_plan_confirmed,
                ),
                cloud_approved=cloud_approved,
            )

    assert ("api.cloudflare.com" in calls) is cloudflare_called


def test_openrouter_auth_failure_skips_cloudflare_when_unconfigured() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        return httpx.Response(
            401, json={"error": {"message": "secret detail"}}
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable) as error:
            plan_job_search(
                OpenRouterSettings("or-test-key", "", cloud_enabled=True),
                ["jobs"],
                client=client,
                cloud_approved=True,
            )

    assert "secret detail" not in str(error.value)
    assert str(error.value) == "OpenRouter rejected the API key"
    assert hosts == ["openrouter.ai", "openrouter.ai"]


def test_cloudflare_rate_limit_has_safe_error() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        if request.url.host == "openrouter.ai":
            return httpx.Response(
                429,
                json={
                    "error": {
                        "metadata": {
                            "limit_source": "openrouter_free_tier_daily",
                        }
                    }
                },
            )
        return httpx.Response(429, text="sensitive Cloudflare response")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(
            GenerationUnavailable, match="Cloudflare Workers AI free quota"
        ) as error:
            plan_job_search(
                OpenRouterSettings("", "", cloud_enabled=True),
                ["jobs"],
                client=client,
                cloudflare_settings=CloudflareSettings(
                    "test-account", "cf-test-token", free_plan_confirmed=True
                ),
                cloud_approved=True,
            )
    assert "sensitive" not in str(error.value)
    assert hosts == ["api.cloudflare.com"]


def test_cloudflare_non_rate_limit_failure_does_not_use_openrouter() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(401, text="private token detail")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(
            GenerationUnavailable,
            match="Cloudflare Workers AI rejected the API token",
        ) as error:
            plan_job_search(
                OpenRouterSettings("or-test-key", "", cloud_enabled=True),
                ["jobs"],
                client=client,
                cloudflare_settings=CloudflareSettings(
                    "test-account", "cf-test-token", free_plan_confirmed=True
                ),
                cloud_approved=True,
            )

    assert "private token detail" not in str(error.value)
    assert hosts == ["api.cloudflare.com"]


def test_cloudflare_missing_tool_call_uses_openrouter_backup() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.cloudflare.com":
            return httpx.Response(
                200,
                json={
                    "model": CLOUDFLARE_MODEL,
                    "choices": [
                        {"message": {"content": "private model response"}}
                    ],
                },
            )
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "model": MODEL,
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "search_jobs",
                                        "arguments": '{"skill":"Python"}',
                                    }
                                }
                            ]
                        }
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = plan_job_search(
            OpenRouterSettings("or-test-key", "", cloud_enabled=True),
            ["remote Python jobs in France"],
            client=client,
            cloudflare_settings=CloudflareSettings(
                "test-account", "cf-test-token", free_plan_confirmed=True
            ),
            cloud_approved=True,
        )

    assert result.provider == "openrouter"
    assert result.model == MODEL
    assert result.arguments == '{"skill":"Python"}'
    assert result.fallback_reason == (
        "Cloudflare Workers AI did not return the required "
        "search tool call; used OpenRouter."
    )
    assert hosts == [
        "api.cloudflare.com",
        "openrouter.ai",
        "openrouter.ai",
    ]


def test_missing_tool_call_and_busy_openrouter_report_both_failures() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        if request.url.host == "api.cloudflare.com":
            return httpx.Response(
                200,
                json={
                    "model": CLOUDFLARE_MODEL,
                    "choices": [{"message": {"content": "private response"}}],
                },
            )
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                    ]
                },
            )
        return httpx.Response(
            429,
            json={
                "error": {
                    "metadata": {
                        "limit_source": "upstream_provider_shared_pool",
                    }
                }
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(
            GenerationUnavailable,
            match=(
                "Cloudflare Workers AI did not return the required search "
                "tool call; OpenRouter backup is rate-limited"
            ),
        ) as error:
            plan_job_search(
                OpenRouterSettings("or-test-key", "", cloud_enabled=True),
                ["remote Python jobs in France"],
                client=client,
                cloudflare_settings=CloudflareSettings(
                    "test-account", "cf-test-token", free_plan_confirmed=True
                ),
                cloud_approved=True,
            )

    assert "private response" not in str(error.value)
    assert hosts == [
        "api.cloudflare.com",
        "openrouter.ai",
        "openrouter.ai",
    ]


def test_missing_cloudflare_tool_call_without_openrouter_key() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(
            200,
            json={
                "model": CLOUDFLARE_MODEL,
                "choices": [
                    {"message": {"content": "private model response"}}
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(
            GenerationUnavailable,
            match="Cloudflare Workers AI did not return the required",
        ) as error:
            plan_job_search(
                OpenRouterSettings("", "", cloud_enabled=True),
                ["remote Python jobs in France"],
                client=client,
                cloudflare_settings=CloudflareSettings(
                    "test-account", "cf-test-token", free_plan_confirmed=True
                ),
                cloud_approved=True,
            )

    assert "private model response" not in str(error.value)
    assert error.value.reason == "invalid_tool_call"
    assert hosts == ["api.cloudflare.com"]


@pytest.mark.parametrize(
    ("finish_reason", "message", "expected"),
    [
        (
            "length",
            {"tool_calls": [], "reasoning": "private reasoning"},
            "finish_reason=length tool_calls=empty has_content=False "
            "has_reasoning=True has_legacy_function_call=False",
        ),
        (
            "private finish reason",
            {
                "tool_calls": None,
                "content": "private response",
                "function_call": {"name": "private function"},
            },
            "finish_reason=other tool_calls=null has_content=True "
            "has_reasoning=False has_legacy_function_call=True",
        ),
    ],
)
def test_missing_cloudflare_tool_call_logs_only_safe_structure(
    caplog: pytest.LogCaptureFixture,
    finish_reason: str,
    message: dict[str, object],
    expected: str,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": CLOUDFLARE_MODEL,
                "choices": [
                    {"finish_reason": finish_reason, "message": message}
                ],
            },
        )

    with (
        caplog.at_level(logging.WARNING, logger="uvicorn.error"),
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(GenerationUnavailable),
    ):
        plan_job_search(
            OpenRouterSettings("", "", cloud_enabled=True),
            ["private question"],
            client=client,
            cloudflare_settings=CloudflareSettings(
                "test-account", "cf-test-token", free_plan_confirmed=True
            ),
            cloud_approved=True,
        )

    assert "cloudflare_missing_tool_call diagnostic_id=" in caplog.text
    assert expected in caplog.text
    assert "private" not in caplog.text
    assert "cf-test-token" not in caplog.text


def test_tool_planning_rejects_non_tool_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": MODEL,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {
                                "prompt": "0",
                                "completion": "0",
                                "request": "0",
                            },
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "model": MODEL,
                "choices": [{"message": {"content": "invented"}}],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match="could not plan"):
            plan_job_search(
                OpenRouterSettings("test-key", MODEL, cloud_enabled=True),
                ["jobs"],
                client=client,
            )


@pytest.mark.parametrize(
    ("pinned", "second_valid", "expected_attempts"),
    [(False, True, 2), (False, False, 2), (True, True, 1)],
)
def test_missing_tool_call_falls_back_once(
    monkeypatch: pytest.MonkeyPatch,
    pinned: bool,
    second_valid: bool,
    expected_attempts: int,
) -> None:
    monkeypatch.setattr(
        "careersignal.llm_gateway.random.shuffle", lambda _: None
    )
    models = ["example/a:free", "example/b:free", "example/c:free"]
    attempts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": model,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                        for model in models
                    ]
                },
            )
        body = json.loads(request.content)
        attempts.append(body["model"])
        message: dict[str, object] = (
            {
                "tool_calls": [
                    {"function": {"name": "search_jobs", "arguments": "{}"}}
                ]
            }
            if len(attempts) == 2 and second_valid
            else {"content": "not a tool call"}
        )
        return httpx.Response(
            200,
            json={
                "model": models[1]
                if body["model"] == "openrouter/free"
                else body["model"],
                "choices": [{"message": message}],
            },
        )

    settings = OpenRouterSettings(
        "test-key", models[0] if pinned else "", cloud_enabled=True
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        if expected_attempts == 2 and second_valid:
            result = plan_job_search(settings, ["jobs"], client=client)
            assert result.model == models[0]
            assert result.fallback_reason
        else:
            with pytest.raises(GenerationUnavailable, match="could not plan"):
                plan_job_search(settings, ["jobs"], client=client)
    assert attempts == (
        [models[0]]
        if pinned
        else ["openrouter/free", models[0]][:expected_attempts]
    )


@pytest.mark.parametrize(
    "extra",
    [
        {"error": {"code": 403}},
        {"choice_error": {"code": 403}},
        {"finish_reason": "content_filter"},
        {"refusal": "Declined"},
        {"multiple_calls": True},
    ],
)
def test_model_refusals_and_multiple_calls_do_not_trigger_fallback(
    monkeypatch: pytest.MonkeyPatch, extra: dict[str, object]
) -> None:
    monkeypatch.setattr(
        "careersignal.llm_gateway.random.shuffle", lambda _: None
    )
    attempts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "id": model,
                            "supported_parameters": ["tools", "tool_choice"],
                            "pricing": {"prompt": "0", "completion": "0"},
                        }
                        for model in ("example/a:free", "example/b:free")
                    ]
                },
            )
        model = json.loads(request.content)["model"]
        attempts.append(model)
        message: dict[str, object] = {"content": "not a tool call"}
        choice: dict[str, object] = {"message": message}
        body: dict[str, object] = {
            "model": "example/a:free",
            "choices": [choice],
        }
        if "error" in extra:
            body["error"] = extra["error"]
        if "choice_error" in extra:
            choice["error"] = extra["choice_error"]
        if "finish_reason" in extra:
            choice["finish_reason"] = extra["finish_reason"]
        if "refusal" in extra:
            message["refusal"] = extra["refusal"]
        if "multiple_calls" in extra:
            message["tool_calls"] = [{}, {}]
        return httpx.Response(200, json=body)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(GenerationUnavailable, match="could not plan"):
            plan_job_search(
                OpenRouterSettings("test-key", "", cloud_enabled=True),
                ["jobs"],
                client=client,
            )
    assert attempts == ["openrouter/free"]
