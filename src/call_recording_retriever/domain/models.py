"""Domain models used by the retrieval workflow."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any


class Direction(StrEnum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class DownloadStatus(StrEnum):
    PENDING = "pending"
    DOWNLOADED = "downloaded"
    SKIPPED_DUPLICATE = "skipped_duplicate"
    NO_CONTENT_URI = "no_content_uri"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class SearchWindow:
    direction: Direction
    phone: str
    start: datetime
    end: datetime


@dataclass(frozen=True, slots=True)
class SessionKeys:
    session_ids: frozenset[str] = field(default_factory=frozenset)
    telephony_session_ids: frozenset[str] = field(default_factory=frozenset)

    @property
    def is_empty(self) -> bool:
        return not self.session_ids and not self.telephony_session_ids


@dataclass(slots=True)
class RecordingArtifact:
    recording_id: str
    content_uri: str | None
    source_type: str
    leg_index: int
    start_time: str | None
    duration_seconds: int | None
    action: str | None
    result: str | None
    extension_name: str | None
    parent_record_id: str | None
    session_id: str | None
    telephony_session_id: str | None
    metadata: dict[str, Any] = field(default_factory=dict)
    status: DownloadStatus = DownloadStatus.PENDING
    downloaded_file: Path | None = None
    file_size_bytes: int | None = None
    sha256: str | None = None
    duplicate_of: str | None = None
    error: str | None = None
