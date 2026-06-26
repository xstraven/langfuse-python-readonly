"""Reviewed read-only route manifest for the Langfuse public API."""

from __future__ import annotations

import re
import typing
from dataclasses import dataclass
from urllib.parse import urlsplit

from ._errors import LangfuseReadonlyBlockedError


@dataclass(frozen=True)
class Route:
    """A reviewed GET route template."""

    template: str
    reason: str


OBSERVABILITY_READ_ROUTES: tuple[Route, ...] = (
    Route("api/public/annotation-queues", "list annotation queues"),
    Route("api/public/annotation-queues/{queue_id}", "get annotation queue"),
    Route("api/public/annotation-queues/{queue_id}/items", "list queue items"),
    Route(
        "api/public/annotation-queues/{queue_id}/items/{item_id}",
        "get queue item",
    ),
    Route("api/public/comments", "list comments"),
    Route("api/public/comments/{comment_id}", "get comment"),
    Route("api/public/dataset-items", "list dataset items"),
    Route("api/public/dataset-items/{item_id}", "get dataset item"),
    Route("api/public/dataset-run-items", "list dataset run items"),
    Route("api/public/datasets/{dataset_name}/runs", "list dataset runs"),
    Route("api/public/datasets/{dataset_name}/runs/{run_name}", "get dataset run"),
    Route("api/public/health", "health check"),
    Route("api/public/media/{media_id}", "get media metadata"),
    Route("api/public/metrics", "query legacy metrics"),
    Route("api/public/models", "list model definitions"),
    Route("api/public/models/{model_id}", "get model definition"),
    Route("api/public/observations", "list legacy observations"),
    Route("api/public/observations/{observation_id}", "get legacy observation"),
    Route("api/public/score-configs", "list score configs"),
    Route("api/public/score-configs/{config_id}", "get score config"),
    Route("api/public/sessions", "list sessions"),
    Route("api/public/sessions/{session_id}", "get session"),
    Route("api/public/traces", "list traces"),
    Route("api/public/traces/{trace_id}", "get trace"),
    Route("api/public/v2/datasets", "list datasets"),
    Route("api/public/v2/datasets/{dataset_name}", "get dataset"),
    Route("api/public/v2/metrics", "query metrics"),
    Route("api/public/v2/observations", "list observations"),
    Route("api/public/v2/prompts", "list prompts"),
    Route("api/public/v2/prompts/{prompt_name}", "get prompt"),
    Route("api/public/v2/scores", "list scores"),
    Route("api/public/v2/scores/{score_id}", "get score"),
    Route("api/public/v3/scores", "list scores v3"),
)

ADMIN_READ_ROUTES: tuple[Route, ...] = (
    Route("api/public/integrations/blob-storage", "list blob storage integrations"),
    Route(
        "api/public/integrations/blob-storage/{integration_id}",
        "get blob storage integration",
    ),
    Route("api/public/llm-connections", "list LLM connections"),
    Route("api/public/organizations/apiKeys", "list organization API keys"),
    Route("api/public/organizations/memberships", "list organization memberships"),
    Route("api/public/organizations/projects", "list organization projects"),
    Route("api/public/projects", "list projects"),
    Route("api/public/projects/{project_id}/apiKeys", "list project API keys"),
    Route("api/public/projects/{project_id}/memberships", "list project memberships"),
    Route("api/public/scim/ResourceTypes", "get SCIM resource types"),
    Route("api/public/scim/Schemas", "get SCIM schemas"),
    Route("api/public/scim/ServiceProviderConfig", "get SCIM service config"),
    Route("api/public/scim/Users", "list SCIM users"),
    Route("api/public/scim/Users/{user_id}", "get SCIM user"),
)

UNSTABLE_READ_ROUTES: tuple[Route, ...] = (
    Route("api/public/unstable/evaluation-rules", "list evaluation rules"),
    Route(
        "api/public/unstable/evaluation-rules/{evaluation_rule_id}",
        "get evaluation rule",
    ),
    Route("api/public/unstable/evaluators", "list evaluators"),
    Route("api/public/unstable/evaluators/{evaluator_id}", "get evaluator"),
)


def allowed_routes(
    *,
    admin_read: bool = False,
    unstable_read: bool = False,
) -> tuple[Route, ...]:
    """Return the route manifest enabled by the selected profile."""

    routes = OBSERVABILITY_READ_ROUTES
    if admin_read:
        routes = routes + ADMIN_READ_ROUTES
    if unstable_read:
        routes = routes + UNSTABLE_READ_ROUTES

    return routes


def validate_get_path(
    path: str,
    *,
    admin_read: bool = False,
    unstable_read: bool = False,
) -> str:
    """Normalize and validate a path against the reviewed GET allowlist."""

    normalized_path = _normalize_path(path)

    for route in allowed_routes(admin_read=admin_read, unstable_read=unstable_read):
        if _matches(route.template, normalized_path):
            return normalized_path

    message = f"Langfuse read-only client blocked unreviewed GET route: {path}"
    raise LangfuseReadonlyBlockedError(message)


def _normalize_path(path: str) -> str:
    split_path = urlsplit(path)
    if split_path.scheme or split_path.netloc:
        message = "Langfuse read-only client only accepts relative API paths"
        raise LangfuseReadonlyBlockedError(message)

    if split_path.query or split_path.fragment:
        message = "Langfuse read-only client keeps query parameters separate"
        raise LangfuseReadonlyBlockedError(message)

    normalized_path = split_path.path.lstrip("/")
    if "\\" in normalized_path:
        message = "Langfuse read-only client blocked a path with backslashes"
        raise LangfuseReadonlyBlockedError(message)

    lowered_path = normalized_path.lower()
    if "%2f" in lowered_path or "%5c" in lowered_path:
        message = "Langfuse read-only client blocked an encoded path separator"
        raise LangfuseReadonlyBlockedError(message)

    segments = normalized_path.split("/")
    if any(segment in {"", ".", ".."} for segment in segments):
        message = "Langfuse read-only client blocked an unsafe API path"
        raise LangfuseReadonlyBlockedError(message)

    if not normalized_path.startswith("api/public/"):
        message = "Langfuse read-only client only allows /api/public routes"
        raise LangfuseReadonlyBlockedError(message)

    return normalized_path


def _matches(template: str, path: str) -> bool:
    expression = "^" + re.escape(template) + "$"
    expression = re.sub(r"\\\{[^/]+\\\}", r"[^/]+", expression)

    return re.match(expression, path) is not None


def route_templates(routes: typing.Iterable[Route]) -> tuple[str, ...]:
    """Return route templates as plain strings for diagnostics and tests."""

    return tuple(route.template for route in routes)
