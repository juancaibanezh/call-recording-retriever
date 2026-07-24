"""Use case for locating, correlating, and downloading recording segments."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from call_recording_retriever.domain.correlation import (
    belongs_to_session,
    collect_session_keys,
    record_matches_search,
)
from call_recording_retriever.domain.models import (
    DownloadStatus,
    RecordingArtifact,
    SearchWindow,
)

from .ports import CallLogGateway, RunRepository


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    run_dir: Path
    raw_records_file: Path
    manifest_file: Path
    matching_records: int
    artifacts: tuple[RecordingArtifact, ...]


class RetrieveRecordings:
    def __init__(self, gateway: CallLogGateway, repository: RunRepository) -> None:
        self._gateway = gateway
        self._repository = repository

    def execute(
        self,
        search: SearchWindow,
        *,
        download: bool = True,
        skip_duplicates: bool = False,
    ) -> RetrievalResult:
        seed_candidates = self._gateway.find_seed_records(search)
        seeds = [
            record
            for record in seed_candidates
            if record_matches_search(record, search.phone, search.direction)
        ]
        if not seeds:
            raise LookupError("No call records matched the requested phone, direction, and window.")

        keys = collect_session_keys(seeds)
        if keys.is_empty:
            raise LookupError("Matching records did not contain session identifiers.")

        all_records = self._gateway.get_records_in_window(search)
        correlated = [record for record in all_records if belongs_to_session(record, keys)]
        artifacts = self._extract_artifacts(correlated)

        run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        run_dir = self._repository.prepare(run_id)
        raw_file = self._repository.save_raw_records(run_dir, correlated)

        if download:
            self._download_all(run_dir, artifacts, skip_duplicates=skip_duplicates)

        manifest_file = self._repository.save_manifest(run_dir, artifacts)
        return RetrievalResult(
            run_dir=run_dir,
            raw_records_file=raw_file,
            manifest_file=manifest_file,
            matching_records=len(correlated),
            artifacts=tuple(artifacts),
        )

    def _download_all(
        self,
        run_dir: Path,
        artifacts: list[RecordingArtifact],
        *,
        skip_duplicates: bool,
    ) -> None:
        seen_hashes: dict[str, str] = {}
        for index, artifact in enumerate(artifacts, start=1):
            if not artifact.content_uri:
                artifact.status = DownloadStatus.NO_CONTENT_URI
                continue
            try:
                content, content_type = self._gateway.download(artifact.content_uri)
                if not content:
                    raise ValueError("Recording response was empty.")
                digest = hashlib.sha256(content).hexdigest()
                artifact.sha256 = digest
                artifact.file_size_bytes = len(content)
                if digest in seen_hashes and skip_duplicates:
                    artifact.status = DownloadStatus.SKIPPED_DUPLICATE
                    artifact.duplicate_of = seen_hashes[digest]
                    continue
                suffix = ".mp3" if "mpeg" in content_type.lower() else ".wav"
                filename = self._filename(index, artifact, suffix)
                path = self._repository.write_audio_atomic(run_dir, filename, content)
                artifact.downloaded_file = path
                artifact.status = DownloadStatus.DOWNLOADED
                if digest in seen_hashes:
                    artifact.duplicate_of = seen_hashes[digest]
                else:
                    seen_hashes[digest] = filename
            except Exception as exc:  # boundary: preserve failure in manifest
                artifact.status = DownloadStatus.FAILED
                artifact.error = str(exc)

    @staticmethod
    def _filename(index: int, artifact: RecordingArtifact, suffix: str) -> str:
        timestamp = _safe_filename(artifact.start_time or "unknown_time")
        duration = artifact.duration_seconds if artifact.duration_seconds is not None else "unknown"
        recording_id = _safe_filename(artifact.recording_id or "unknown_id")
        return f"{index:02d}_{timestamp}_{duration}s_{recording_id}{suffix}"

    @staticmethod
    def _extract_artifacts(records: list[dict[str, Any]]) -> list[RecordingArtifact]:
        artifacts: list[RecordingArtifact] = []
        for record in records:
            items: list[tuple[str, int, dict[str, Any]]] = [("record", 0, record)]
            items.extend(
                ("leg", index, leg)
                for index, leg in enumerate(record.get("legs", []) or [], start=1)
                if isinstance(leg, dict)
            )
            for source_type, leg_index, item in items:
                recording = item.get("recording") or {}
                if not recording:
                    continue
                extension = item.get("extension") or {}
                artifacts.append(
                    RecordingArtifact(
                        recording_id=str(recording.get("id") or ""),
                        content_uri=recording.get("contentUri"),
                        source_type=source_type,
                        leg_index=leg_index,
                        start_time=item.get("startTime") or record.get("startTime"),
                        duration_seconds=item.get("duration") or record.get("duration"),
                        action=item.get("action"),
                        result=item.get("result"),
                        extension_name=extension.get("name"),
                        parent_record_id=record.get("id"),
                        session_id=item.get("sessionId") or record.get("sessionId"),
                        telephony_session_id=(
                            item.get("telephonySessionId") or record.get("telephonySessionId")
                        ),
                        metadata={"recording_type": recording.get("type")},
                    )
                )
        return artifacts


def _safe_filename(value: object) -> str:
    import re

    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value or ""))
    return cleaned.strip("_") or "unknown"
