"""Read-only Langfuse API client.

This package is intentionally separate from the full Langfuse SDK. It exposes
only reviewed read routes and does not start tracing exporters, ingestion
queues, media upload workers, or other background write machinery.
"""

from ._client import AsyncLangfuseReadonly, LangfuseReadonly
from ._errors import (
    LangfuseReadonlyAPIError,
    LangfuseReadonlyBlockedError,
    LangfuseReadonlyConfigurationError,
    LangfuseReadonlyError,
)

__version__ = "1.0.0"

__all__ = [
    "AsyncLangfuseReadonly",
    "LangfuseReadonly",
    "LangfuseReadonlyAPIError",
    "LangfuseReadonlyBlockedError",
    "LangfuseReadonlyConfigurationError",
    "LangfuseReadonlyError",
    "__version__",
]
