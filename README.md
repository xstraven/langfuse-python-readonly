# langfuse-readonly

A small, fail-closed Python client for read-only access to the Langfuse public API.

This package is intentionally separate from the full `langfuse` SDK. It does not
start tracing exporters, ingestion queues, media upload workers, score workers, or
other background write machinery. Every request goes through an explicit reviewed
GET route allowlist.

The v1 route manifest covers all 51 `GET` routes in the generated Langfuse
OpenAPI spec as of 2026-06-26. New Langfuse routes are blocked until they are
reviewed and added to the manifest.

## Install

```bash
uv add langfuse-readonly
```

For local development:

```bash
uv sync --all-groups
uv run pytest
uv run ruff check .
uv run mypy src/langfuse_readonly --no-error-summary
```

## Usage

```python
from langfuse_readonly import LangfuseReadonly

client = LangfuseReadonly(
    public_key="pk-lf-...",
    secret_key="sk-lf-...",
    base_url="https://cloud.langfuse.com",
)

trace = client.traces.get("trace-id", fields="core,scores,metrics")
client.close()
```

Async usage is available with the same resource names:

```python
from langfuse_readonly import AsyncLangfuseReadonly

async with AsyncLangfuseReadonly() as client:
    prompts = await client.prompts.list(limit=10)
```

Environment variables are also supported:

- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_BASE_URL`
- `LANGFUSE_HOST`

## Security model

This package is a client-side guardrail, not a hard security boundary. If an
untrusted agent can read the Langfuse secret key or make raw HTTP requests, it can
bypass this library. For high-risk agent deployments, put the real Langfuse key
behind a separate read-only broker/proxy and expose only the reviewed operations.

The client always sends Basic Auth using the configured Langfuse public and
secret keys. It does not store credentials outside the process, and it does not
provide access to the underlying HTTP client.

## Route profiles

By default, the client exposes observability-oriented reads such as traces,
observations, prompts, datasets, scores, sessions, models, metrics, comments, and
annotation queue reads.

Administrative read endpoints are opt-in:

```python
client = LangfuseReadonly(admin_read=True)
projects = client.admin.list_projects()
```

Unstable evaluation endpoints are also opt-in:

```python
client = LangfuseReadonly(unstable_read=True)
evaluators = client.unstable.list_evaluators()
```

## What is blocked

The client blocks:

- all non-GET methods
- unreviewed routes
- absolute request paths
- cross-origin requests
- query strings embedded in paths
- `..`, empty, or dot path segments
- encoded path separators such as `%2F`
- redirects

## Supported surface

Default resources:

- `annotation_queues`
- `comments`
- `dataset_items`
- `dataset_run_items`
- `datasets`
- `health`
- `media`
- `metrics`
- `models`
- `observations`
- `prompts`
- `score_configs`
- `scores`
- `sessions`
- `traces`

Opt-in resources:

- `admin` with `admin_read=True`
- `unstable` with `unstable_read=True`

All resource methods return decoded JSON (`typing.Any`) to track Langfuse API
responses without maintaining a second schema layer in this guardrail package.

## Publishing checklist

```bash
UV_CACHE_DIR=.uv-cache uv run pytest
UV_CACHE_DIR=.uv-cache uv run ruff check .
UV_CACHE_DIR=.uv-cache uv run mypy src/langfuse_readonly tests --no-error-summary
UV_CACHE_DIR=.uv-cache uv build
```
