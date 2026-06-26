"""Small read-only Langfuse client with a fail-closed transport guard."""

from __future__ import annotations

import os
import typing
from urllib.parse import quote, urlsplit, urlunsplit

import httpx

from ._errors import (
    LangfuseReadonlyAPIError,
    LangfuseReadonlyBlockedError,
    LangfuseReadonlyConfigurationError,
)
from ._routes import allowed_routes, route_templates, validate_get_path

Json = typing.Any
Params = typing.Mapping[str, typing.Any]


class LangfuseReadonly:
    """Synchronous read-only client for reviewed Langfuse public API routes."""

    def __init__(
        self,
        *,
        public_key: str | None = None,
        secret_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 20.0,
        admin_read: bool = False,
        unstable_read: bool = False,
        _transport: httpx.BaseTransport | None = None,
    ) -> None:
        credentials = _resolve_credentials(public_key, secret_key)
        self._base_url = _normalize_base_url(base_url)
        self._admin_read = admin_read
        self._unstable_read = unstable_read
        self._client = httpx.Client(
            auth=credentials,
            timeout=timeout,
            follow_redirects=False,
            transport=_transport,
        )

        self.annotation_queues = AnnotationQueuesResource(self)
        self.comments = CommentsResource(self)
        self.dataset_items = DatasetItemsResource(self)
        self.dataset_run_items = DatasetRunItemsResource(self)
        self.datasets = DatasetsResource(self)
        self.health = HealthResource(self)
        self.media = MediaResource(self)
        self.metrics = MetricsResource(self)
        self.models = ModelsResource(self)
        self.observations = ObservationsResource(self)
        self.prompts = PromptsResource(self)
        self.score_configs = ScoreConfigsResource(self)
        self.scores = ScoresResource(self)
        self.sessions = SessionsResource(self)
        self.traces = TracesResource(self)
        self.admin = AdminReadResource(self)
        self.unstable = UnstableReadResource(self)

    @property
    def allowed_route_templates(self) -> tuple[str, ...]:
        """Reviewed route templates enabled for this client."""

        return route_templates(
            allowed_routes(
                admin_read=self._admin_read,
                unstable_read=self._unstable_read,
            )
        )

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""

        self._client.close()

    def __enter__(self) -> LangfuseReadonly:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: typing.Any,
    ) -> None:
        self.close()

    def _get_json(self, path: str, params: Params | None = None) -> Json:
        return self._request("GET", path, params=params)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Params | None = None,
    ) -> Json:
        normalized_method = method.upper()
        if normalized_method != "GET":
            message = f"Langfuse read-only client blocked {normalized_method} request"
            raise LangfuseReadonlyBlockedError(message)

        normalized_path = validate_get_path(
            path,
            admin_read=self._admin_read,
            unstable_read=self._unstable_read,
        )
        url = _build_url(self._base_url, normalized_path)
        response = self._client.request(
            normalized_method,
            url,
            params=_drop_none(params),
        )
        return _json_or_raise(response)


class AsyncLangfuseReadonly:
    """Asynchronous read-only client for reviewed Langfuse public API routes."""

    def __init__(
        self,
        *,
        public_key: str | None = None,
        secret_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 20.0,
        admin_read: bool = False,
        unstable_read: bool = False,
        _transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        credentials = _resolve_credentials(public_key, secret_key)
        self._base_url = _normalize_base_url(base_url)
        self._admin_read = admin_read
        self._unstable_read = unstable_read
        self._client = httpx.AsyncClient(
            auth=credentials,
            timeout=timeout,
            follow_redirects=False,
            transport=_transport,
        )

        self.annotation_queues = AsyncAnnotationQueuesResource(self)
        self.comments = AsyncCommentsResource(self)
        self.dataset_items = AsyncDatasetItemsResource(self)
        self.dataset_run_items = AsyncDatasetRunItemsResource(self)
        self.datasets = AsyncDatasetsResource(self)
        self.health = AsyncHealthResource(self)
        self.media = AsyncMediaResource(self)
        self.metrics = AsyncMetricsResource(self)
        self.models = AsyncModelsResource(self)
        self.observations = AsyncObservationsResource(self)
        self.prompts = AsyncPromptsResource(self)
        self.score_configs = AsyncScoreConfigsResource(self)
        self.scores = AsyncScoresResource(self)
        self.sessions = AsyncSessionsResource(self)
        self.traces = AsyncTracesResource(self)
        self.admin = AsyncAdminReadResource(self)
        self.unstable = AsyncUnstableReadResource(self)

    @property
    def allowed_route_templates(self) -> tuple[str, ...]:
        """Reviewed route templates enabled for this client."""

        return route_templates(
            allowed_routes(
                admin_read=self._admin_read,
                unstable_read=self._unstable_read,
            )
        )

    async def close(self) -> None:
        """Close the underlying HTTP connection pool."""

        await self._client.aclose()

    async def __aenter__(self) -> AsyncLangfuseReadonly:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: typing.Any,
    ) -> None:
        await self.close()

    async def _get_json(self, path: str, params: Params | None = None) -> Json:
        return await self._request("GET", path, params=params)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: Params | None = None,
    ) -> Json:
        normalized_method = method.upper()
        if normalized_method != "GET":
            message = f"Langfuse read-only client blocked {normalized_method} request"
            raise LangfuseReadonlyBlockedError(message)

        normalized_path = validate_get_path(
            path,
            admin_read=self._admin_read,
            unstable_read=self._unstable_read,
        )
        url = _build_url(self._base_url, normalized_path)
        response = await self._client.request(
            normalized_method,
            url,
            params=_drop_none(params),
        )
        return _json_or_raise(response)


class AnnotationQueuesResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/annotation-queues", params)

    def get(self, queue_id: str) -> Json:
        return self._client._get_json(
            f"api/public/annotation-queues/{_segment(queue_id)}"
        )

    def list_items(self, queue_id: str, **params: typing.Any) -> Json:
        return self._client._get_json(
            f"api/public/annotation-queues/{_segment(queue_id)}/items",
            params,
        )

    def get_item(self, queue_id: str, item_id: str) -> Json:
        return self._client._get_json(
            "api/public/annotation-queues/"
            f"{_segment(queue_id)}/items/{_segment(item_id)}"
        )


class CommentsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/comments", params)

    def get(self, comment_id: str) -> Json:
        return self._client._get_json(f"api/public/comments/{_segment(comment_id)}")


class DatasetItemsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/dataset-items", params)

    def get(self, item_id: str) -> Json:
        return self._client._get_json(f"api/public/dataset-items/{_segment(item_id)}")


class DatasetRunItemsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/dataset-run-items", params)


class DatasetsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/v2/datasets", params)

    def get(self, dataset_name: str) -> Json:
        return self._client._get_json(
            f"api/public/v2/datasets/{_segment(dataset_name)}"
        )

    def list_runs(self, dataset_name: str, **params: typing.Any) -> Json:
        return self._client._get_json(
            f"api/public/datasets/{_segment(dataset_name)}/runs",
            params,
        )

    def get_run(self, dataset_name: str, run_name: str) -> Json:
        return self._client._get_json(
            f"api/public/datasets/{_segment(dataset_name)}/runs/{_segment(run_name)}"
        )


class HealthResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def get(self) -> Json:
        return self._client._get_json("api/public/health")


class MediaResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def get(self, media_id: str) -> Json:
        return self._client._get_json(f"api/public/media/{_segment(media_id)}")


class MetricsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def query(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/v2/metrics", params)

    def query_legacy(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/metrics", params)


class ModelsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/models", params)

    def get(self, model_id: str) -> Json:
        return self._client._get_json(f"api/public/models/{_segment(model_id)}")


class ObservationsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/v2/observations", params)

    def list_legacy(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/observations", params)

    def get_legacy(self, observation_id: str, **params: typing.Any) -> Json:
        return self._client._get_json(
            f"api/public/observations/{_segment(observation_id)}",
            params,
        )


class PromptsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/v2/prompts", params)

    def get(self, prompt_name: str, **params: typing.Any) -> Json:
        return self._client._get_json(
            f"api/public/v2/prompts/{_segment(prompt_name)}",
            params,
        )


class ScoreConfigsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/score-configs", params)

    def get(self, config_id: str) -> Json:
        return self._client._get_json(
            f"api/public/score-configs/{_segment(config_id)}"
        )


class ScoresResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/v2/scores", params)

    def list_v3(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/v3/scores", params)

    def get(self, score_id: str) -> Json:
        return self._client._get_json(f"api/public/v2/scores/{_segment(score_id)}")


class SessionsResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/sessions", params)

    def get(self, session_id: str) -> Json:
        return self._client._get_json(f"api/public/sessions/{_segment(session_id)}")


class TracesResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/traces", params)

    def get(self, trace_id: str, **params: typing.Any) -> Json:
        return self._client._get_json(
            f"api/public/traces/{_segment(trace_id)}",
            params,
        )


class AdminReadResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list_blob_storage_integrations(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/integrations/blob-storage", params)

    def get_blob_storage_integration(self, integration_id: str) -> Json:
        return self._client._get_json(
            f"api/public/integrations/blob-storage/{_segment(integration_id)}"
        )

    def list_llm_connections(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/llm-connections", params)

    def list_organization_api_keys(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/organizations/apiKeys", params)

    def list_organization_memberships(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/organizations/memberships", params)

    def list_organization_projects(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/organizations/projects", params)

    def list_projects(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/projects", params)

    def list_project_api_keys(self, project_id: str, **params: typing.Any) -> Json:
        return self._client._get_json(
            f"api/public/projects/{_segment(project_id)}/apiKeys",
            params,
        )

    def list_project_memberships(self, project_id: str, **params: typing.Any) -> Json:
        return self._client._get_json(
            f"api/public/projects/{_segment(project_id)}/memberships",
            params,
        )

    def get_scim_resource_types(self) -> Json:
        return self._client._get_json("api/public/scim/ResourceTypes")

    def get_scim_schemas(self) -> Json:
        return self._client._get_json("api/public/scim/Schemas")

    def get_scim_service_provider_config(self) -> Json:
        return self._client._get_json("api/public/scim/ServiceProviderConfig")

    def list_scim_users(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/scim/Users", params)

    def get_scim_user(self, user_id: str) -> Json:
        return self._client._get_json(f"api/public/scim/Users/{_segment(user_id)}")


class UnstableReadResource:
    def __init__(self, client: LangfuseReadonly) -> None:
        self._client = client

    def list_evaluation_rules(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/unstable/evaluation-rules", params)

    def get_evaluation_rule(self, evaluation_rule_id: str) -> Json:
        return self._client._get_json(
            f"api/public/unstable/evaluation-rules/{_segment(evaluation_rule_id)}"
        )

    def list_evaluators(self, **params: typing.Any) -> Json:
        return self._client._get_json("api/public/unstable/evaluators", params)

    def get_evaluator(self, evaluator_id: str) -> Json:
        return self._client._get_json(
            f"api/public/unstable/evaluators/{_segment(evaluator_id)}"
        )


class AsyncAnnotationQueuesResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/annotation-queues", params)

    async def get(self, queue_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/annotation-queues/{_segment(queue_id)}"
        )

    async def list_items(self, queue_id: str, **params: typing.Any) -> Json:
        return await self._client._get_json(
            f"api/public/annotation-queues/{_segment(queue_id)}/items",
            params,
        )

    async def get_item(self, queue_id: str, item_id: str) -> Json:
        return await self._client._get_json(
            "api/public/annotation-queues/"
            f"{_segment(queue_id)}/items/{_segment(item_id)}"
        )


class AsyncCommentsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/comments", params)

    async def get(self, comment_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/comments/{_segment(comment_id)}"
        )


class AsyncDatasetItemsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/dataset-items", params)

    async def get(self, item_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/dataset-items/{_segment(item_id)}"
        )


class AsyncDatasetRunItemsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/dataset-run-items", params)


class AsyncDatasetsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/v2/datasets", params)

    async def get(self, dataset_name: str) -> Json:
        return await self._client._get_json(
            f"api/public/v2/datasets/{_segment(dataset_name)}"
        )

    async def list_runs(self, dataset_name: str, **params: typing.Any) -> Json:
        return await self._client._get_json(
            f"api/public/datasets/{_segment(dataset_name)}/runs",
            params,
        )

    async def get_run(self, dataset_name: str, run_name: str) -> Json:
        return await self._client._get_json(
            f"api/public/datasets/{_segment(dataset_name)}/runs/{_segment(run_name)}"
        )


class AsyncHealthResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def get(self) -> Json:
        return await self._client._get_json("api/public/health")


class AsyncMediaResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def get(self, media_id: str) -> Json:
        return await self._client._get_json(f"api/public/media/{_segment(media_id)}")


class AsyncMetricsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def query(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/v2/metrics", params)

    async def query_legacy(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/metrics", params)


class AsyncModelsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/models", params)

    async def get(self, model_id: str) -> Json:
        return await self._client._get_json(f"api/public/models/{_segment(model_id)}")


class AsyncObservationsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/v2/observations", params)

    async def list_legacy(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/observations", params)

    async def get_legacy(self, observation_id: str, **params: typing.Any) -> Json:
        return await self._client._get_json(
            f"api/public/observations/{_segment(observation_id)}",
            params,
        )


class AsyncPromptsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/v2/prompts", params)

    async def get(self, prompt_name: str, **params: typing.Any) -> Json:
        return await self._client._get_json(
            f"api/public/v2/prompts/{_segment(prompt_name)}",
            params,
        )


class AsyncScoreConfigsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/score-configs", params)

    async def get(self, config_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/score-configs/{_segment(config_id)}"
        )


class AsyncScoresResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/v2/scores", params)

    async def list_v3(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/v3/scores", params)

    async def get(self, score_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/v2/scores/{_segment(score_id)}"
        )


class AsyncSessionsResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/sessions", params)

    async def get(self, session_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/sessions/{_segment(session_id)}"
        )


class AsyncTracesResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/traces", params)

    async def get(self, trace_id: str, **params: typing.Any) -> Json:
        return await self._client._get_json(
            f"api/public/traces/{_segment(trace_id)}",
            params,
        )


class AsyncAdminReadResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list_blob_storage_integrations(self, **params: typing.Any) -> Json:
        return await self._client._get_json(
            "api/public/integrations/blob-storage",
            params,
        )

    async def get_blob_storage_integration(self, integration_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/integrations/blob-storage/{_segment(integration_id)}"
        )

    async def list_llm_connections(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/llm-connections", params)

    async def list_organization_api_keys(self, **params: typing.Any) -> Json:
        return await self._client._get_json(
            "api/public/organizations/apiKeys",
            params,
        )

    async def list_organization_memberships(self, **params: typing.Any) -> Json:
        return await self._client._get_json(
            "api/public/organizations/memberships",
            params,
        )

    async def list_organization_projects(self, **params: typing.Any) -> Json:
        return await self._client._get_json(
            "api/public/organizations/projects",
            params,
        )

    async def list_projects(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/projects", params)

    async def list_project_api_keys(
        self,
        project_id: str,
        **params: typing.Any,
    ) -> Json:
        return await self._client._get_json(
            f"api/public/projects/{_segment(project_id)}/apiKeys",
            params,
        )

    async def list_project_memberships(
        self,
        project_id: str,
        **params: typing.Any,
    ) -> Json:
        return await self._client._get_json(
            f"api/public/projects/{_segment(project_id)}/memberships",
            params,
        )

    async def get_scim_resource_types(self) -> Json:
        return await self._client._get_json("api/public/scim/ResourceTypes")

    async def get_scim_schemas(self) -> Json:
        return await self._client._get_json("api/public/scim/Schemas")

    async def get_scim_service_provider_config(self) -> Json:
        return await self._client._get_json("api/public/scim/ServiceProviderConfig")

    async def list_scim_users(self, **params: typing.Any) -> Json:
        return await self._client._get_json("api/public/scim/Users", params)

    async def get_scim_user(self, user_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/scim/Users/{_segment(user_id)}"
        )


class AsyncUnstableReadResource:
    def __init__(self, client: AsyncLangfuseReadonly) -> None:
        self._client = client

    async def list_evaluation_rules(self, **params: typing.Any) -> Json:
        return await self._client._get_json(
            "api/public/unstable/evaluation-rules",
            params,
        )

    async def get_evaluation_rule(self, evaluation_rule_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/unstable/evaluation-rules/{_segment(evaluation_rule_id)}"
        )

    async def list_evaluators(self, **params: typing.Any) -> Json:
        return await self._client._get_json(
            "api/public/unstable/evaluators",
            params,
        )

    async def get_evaluator(self, evaluator_id: str) -> Json:
        return await self._client._get_json(
            f"api/public/unstable/evaluators/{_segment(evaluator_id)}"
        )


def _resolve_credentials(
    public_key: str | None,
    secret_key: str | None,
) -> tuple[str, str]:
    resolved_public_key = public_key or os.environ.get("LANGFUSE_PUBLIC_KEY")
    resolved_secret_key = secret_key or os.environ.get("LANGFUSE_SECRET_KEY")

    if not resolved_public_key or not resolved_secret_key:
        message = (
            "Langfuse read-only client requires public_key/secret_key or "
            "LANGFUSE_PUBLIC_KEY/LANGFUSE_SECRET_KEY"
        )
        raise LangfuseReadonlyConfigurationError(message)

    return resolved_public_key, resolved_secret_key


def _normalize_base_url(base_url: str | None) -> str:
    raw_url = (
        base_url
        or os.environ.get("LANGFUSE_BASE_URL")
        or os.environ.get("LANGFUSE_HOST")
        or "https://cloud.langfuse.com"
    )
    parsed = urlsplit(raw_url)

    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        message = "Langfuse read-only client requires an absolute http(s) base URL"
        raise LangfuseReadonlyConfigurationError(message)

    if parsed.username or parsed.password:
        message = "Langfuse read-only client does not accept credentials in base_url"
        raise LangfuseReadonlyConfigurationError(message)

    normalized_path = parsed.path.rstrip("/")
    if normalized_path.endswith("/api/public"):
        normalized_path = normalized_path[: -len("/api/public")]

    normalized = urlunsplit(
        (
            parsed.scheme,
            parsed.netloc,
            normalized_path,
            "",
            "",
        )
    )
    return normalized.rstrip("/")


def _build_url(base_url: str, path: str) -> str:
    url = f"{base_url}/{path}"
    base_parts = urlsplit(base_url)
    url_parts = urlsplit(url)

    if (
        url_parts.scheme != base_parts.scheme
        or url_parts.netloc != base_parts.netloc
        or not url_parts.path.startswith(f"{base_parts.path.rstrip('/')}/api/public/")
    ):
        message = "Langfuse read-only client blocked a cross-origin request"
        raise LangfuseReadonlyBlockedError(message)

    return url


def _segment(value: str) -> str:
    return quote(value, safe="")


def _drop_none(params: Params | None) -> dict[str, typing.Any] | None:
    if params is None:
        return None

    return {key: value for key, value in params.items() if value is not None}


def _json_or_raise(response: httpx.Response) -> Json:
    if 300 <= response.status_code < 400:
        message = "Langfuse read-only client does not follow redirects"
        raise LangfuseReadonlyBlockedError(message)

    if 200 <= response.status_code < 300:
        if response.status_code == 204 or not response.content:
            return None

        return response.json()

    try:
        body: typing.Any = response.json()
    except ValueError:
        body = response.text

    raise LangfuseReadonlyAPIError(
        status_code=response.status_code,
        body=body,
        headers=response.headers,
    )
