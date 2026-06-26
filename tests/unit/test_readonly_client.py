import base64
import inspect
import typing

import httpx
import pytest

from langfuse_readonly import (
    AsyncLangfuseReadonly,
    LangfuseReadonly,
    LangfuseReadonlyAPIError,
    LangfuseReadonlyBlockedError,
    LangfuseReadonlyConfigurationError,
)
from langfuse_readonly._routes import OBSERVABILITY_READ_ROUTES, route_templates


def test_trace_get_uses_only_reviewed_get_route() -> None:
    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        return httpx.Response(200, json={"id": "trace-1"})

    client = LangfuseReadonly(
        public_key="pk",
        secret_key="sk",
        base_url="https://langfuse.example.com",
        _transport=httpx.MockTransport(handler),
    )

    try:
        assert client.traces.get("trace-1", fields="core") == {"id": "trace-1"}
    finally:
        client.close()

    [request] = seen_requests
    assert request.method == "GET"
    assert str(request.url) == (
        "https://langfuse.example.com/api/public/traces/trace-1?fields=core"
    )
    assert request.headers["authorization"] == _basic_auth("pk", "sk")


def test_client_blocks_mutating_request_even_through_internal_transport() -> None:
    client = LangfuseReadonly(public_key="pk", secret_key="sk")

    with pytest.raises(LangfuseReadonlyBlockedError, match="blocked POST request"):
        client._request("POST", "api/public/traces")

    client.close()


@pytest.mark.parametrize(
    "path",
    [
        "https://attacker.example/api/public/traces",
        "api/public/traces/../projects",
        "api/public/traces/trace%2Fescape",
        "api/public/traces?limit=1",
        "api/private/traces",
    ],
)
def test_client_blocks_unsafe_paths(path: str) -> None:
    client = LangfuseReadonly(public_key="pk", secret_key="sk")

    with pytest.raises(LangfuseReadonlyBlockedError):
        client._get_json(path)

    client.close()


def test_encoded_path_separator_in_identifier_is_blocked_before_network() -> None:
    client = LangfuseReadonly(public_key="pk", secret_key="sk")

    with pytest.raises(LangfuseReadonlyBlockedError, match="encoded path separator"):
        client.traces.get("trace/escape")

    client.close()


def test_admin_routes_are_opt_in() -> None:
    blocked_client = LangfuseReadonly(public_key="pk", secret_key="sk")

    with pytest.raises(LangfuseReadonlyBlockedError, match="unreviewed GET route"):
        blocked_client.admin.list_projects()

    blocked_client.close()

    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        return httpx.Response(200, json={"data": []})

    allowed_client = LangfuseReadonly(
        public_key="pk",
        secret_key="sk",
        admin_read=True,
        _transport=httpx.MockTransport(handler),
    )

    try:
        assert allowed_client.admin.list_projects() == {"data": []}
    finally:
        allowed_client.close()

    assert seen_requests[0].url.path == "/api/public/projects"


def test_unstable_routes_are_opt_in() -> None:
    client = LangfuseReadonly(public_key="pk", secret_key="sk")

    with pytest.raises(LangfuseReadonlyBlockedError, match="unreviewed GET route"):
        client.unstable.list_evaluators()

    client.close()


def test_public_surface_does_not_advertise_write_methods() -> None:
    client = LangfuseReadonly(public_key="pk", secret_key="sk")
    forbidden_names = {
        "create",
        "delete",
        "patch",
        "post",
        "put",
        "request",
        "score",
        "trace",
        "update",
        "upsert",
    }

    try:
        for attribute_name, value in vars(client).items():
            if attribute_name.startswith("_"):
                continue

            for name, member in inspect.getmembers(value, inspect.ismethod):
                if name.startswith("_"):
                    continue

                assert name not in forbidden_names
                assert not name.startswith(("create_", "delete_", "update_", "upsert_"))
                assert typing.get_type_hints(member).get("return") is typing.Any
    finally:
        client.close()


def test_configuration_comes_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "env-pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "env-sk")
    monkeypatch.setenv("LANGFUSE_BASE_URL", "https://langfuse.example.com/api/public")

    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        return httpx.Response(200, json={"status": "ok"})

    client = LangfuseReadonly(_transport=httpx.MockTransport(handler))

    try:
        assert client.health.get() == {"status": "ok"}
    finally:
        client.close()

    assert str(seen_requests[0].url) == (
        "https://langfuse.example.com/api/public/health"
    )


def test_missing_credentials_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)

    with pytest.raises(LangfuseReadonlyConfigurationError):
        LangfuseReadonly()


def test_api_error_exposes_status_and_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "nope"})

    client = LangfuseReadonly(
        public_key="pk",
        secret_key="sk",
        _transport=httpx.MockTransport(handler),
    )

    try:
        with pytest.raises(LangfuseReadonlyAPIError) as exc_info:
            client.traces.list()
    finally:
        client.close()

    assert exc_info.value.status_code == 403
    assert exc_info.value.body == {"message": "nope"}


def test_redirects_are_not_followed() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "https://attacker.example"})

    client = LangfuseReadonly(
        public_key="pk",
        secret_key="sk",
        _transport=httpx.MockTransport(handler),
    )

    try:
        with pytest.raises(LangfuseReadonlyBlockedError, match="does not follow"):
            client.traces.list()
    finally:
        client.close()


def test_manifest_includes_current_observability_routes() -> None:
    templates = route_templates(OBSERVABILITY_READ_ROUTES)

    assert "api/public/traces" in templates
    assert "api/public/v2/prompts/{prompt_name}" in templates
    assert "api/public/v2/datasets/{dataset_name}" in templates
    assert "api/public/v3/scores" in templates
    assert "api/public/projects" not in templates


@pytest.mark.asyncio
async def test_async_client_uses_same_guard() -> None:
    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        return httpx.Response(200, json={"data": []})

    client = AsyncLangfuseReadonly(
        public_key="pk",
        secret_key="sk",
        base_url="https://langfuse.example.com",
        _transport=httpx.MockTransport(handler),
    )

    try:
        assert await client.prompts.list(limit=1) == {"data": []}
    finally:
        await client.close()

    assert seen_requests[0].method == "GET"
    assert str(seen_requests[0].url) == (
        "https://langfuse.example.com/api/public/v2/prompts?limit=1"
    )


def _basic_auth(username: str, password: str) -> str:
    encoded = base64.b64encode(f"{username}:{password}".encode()).decode()
    return f"Basic {encoded}"
