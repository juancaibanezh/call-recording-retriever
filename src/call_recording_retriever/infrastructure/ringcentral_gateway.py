"""RingCentral SDK adapter."""

from __future__ import annotations

import random
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any

from ringcentral import SDK
from ringcentral.http.api_exception import ApiException

from call_recording_retriever.domain.models import SearchWindow


class RingCentralGateway:
    CALL_LOG_PATH = "/restapi/v1.0/account/~/call-log"

    def __init__(
        self,
        *,
        client_id: str,
        client_secret: str,
        jwt: str,
        server_url: str,
        max_retries: int = 4,
        retry_base_seconds: float = 2.0,
    ) -> None:
        sdk = SDK(client_id, client_secret, server_url)
        self._platform = sdk.platform()
        self._platform.login(jwt=jwt)
        self._max_retries = max_retries
        self._retry_base_seconds = retry_base_seconds

    def find_seed_records(self, search: SearchWindow) -> list[dict[str, Any]]:
        params = self._base_params(search)
        params["phoneNumber"] = search.phone
        return self._get_all_pages(self.CALL_LOG_PATH, params)

    def get_records_in_window(self, search: SearchWindow) -> list[dict[str, Any]]:
        return self._get_all_pages(self.CALL_LOG_PATH, self._base_params(search))

    def download(self, content_uri: str) -> tuple[bytes, str]:
        response = self._get(content_uri)
        raw = response.response()
        return raw.content, raw.headers.get("Content-Type", "application/octet-stream")

    def _base_params(self, search: SearchWindow) -> dict[str, Any]:
        return {
            "dateFrom": _format_datetime(search.start),
            "dateTo": _format_datetime(search.end),
            "view": "Detailed",
            "recordingType": "All",
            "perPage": 1000,
        }

    def _get_all_pages(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        while True:
            response = self._get(path, params)
            data = response.json_dict()
            records.extend(data.get("records", []))
            next_page = data.get("navigation", {}).get("nextPage", {}).get("uri")
            if not next_page:
                return records
            path = next_page
            params = {}

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        for attempt in range(1, self._max_retries + 1):
            try:
                return self._platform.get(path, params or {})
            except ApiException as exc:
                if attempt >= self._max_retries or not _is_retryable(exc):
                    raise
                time.sleep(self._retry_delay(exc, attempt))
        raise RuntimeError("Retry loop exited unexpectedly.")

    def _retry_delay(self, exc: ApiException, attempt: int) -> float:
        retry_after = _retry_after_seconds(exc)
        if retry_after is not None:
            return retry_after
        exponential = float(self._retry_base_seconds * (2 ** (attempt - 1)))
        jitter = float(random.uniform(0.0, min(1.0, exponential / 4)))
        return exponential + jitter


def _format_datetime(value: datetime) -> str:
    return value.isoformat(timespec="seconds")


def _is_retryable(exc: ApiException) -> bool:
    text = str(exc).lower()
    return any(token in text for token in ("http 429", "too many requests", "http 503", "cmn-201"))


def _retry_after_seconds(exc: ApiException) -> float | None:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", {}) or {}
    value = headers.get("Retry-After")
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            return max(
                0.0, (parsedate_to_datetime(value) - datetime.now().astimezone()).total_seconds()
            )
        except (TypeError, ValueError):
            return None
