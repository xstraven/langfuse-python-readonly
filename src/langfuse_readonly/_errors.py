"""Exceptions raised by the read-only Langfuse client."""

from __future__ import annotations

import typing


class LangfuseReadonlyError(Exception):
    """Base error for the read-only Langfuse client."""


class LangfuseReadonlyConfigurationError(LangfuseReadonlyError):
    """Raised when the client cannot be configured safely."""


class LangfuseReadonlyBlockedError(LangfuseReadonlyError):
    """Raised when a request is outside the reviewed read-only surface."""


class LangfuseReadonlyAPIError(LangfuseReadonlyError):
    """Raised when Langfuse returns a non-success response."""

    def __init__(
        self,
        *,
        status_code: int,
        body: typing.Any,
        headers: typing.Mapping[str, str],
    ) -> None:
        message = f"Langfuse read-only API request failed with HTTP {status_code}"
        super().__init__(message)
        self.status_code = status_code
        self.body = body
        self.headers = dict(headers)
