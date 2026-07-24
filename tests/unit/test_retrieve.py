from pathlib import Path

from call_recording_retriever.application.retrieve_recordings import RetrieveRecordings
from call_recording_retriever.domain.models import Direction, DownloadStatus, SearchWindow


class Gateway:
    def find_seed_records(self, search):
        return [
            {
                "id": "r1",
                "direction": "Inbound",
                "from": {"phoneNumber": search.phone},
                "sessionId": "s1",
            }
        ]

    def get_records_in_window(self, search):
        return [
            {"id": "r1", "sessionId": "s1", "recording": {"id": "rec1", "contentUri": "/audio"}}
        ]

    def download(self, content_uri):
        return b"audio", "audio/mpeg"


class Repository:
    def prepare(self, run_id):
        return Path("run")

    def save_raw_records(self, run_dir, records):
        return run_dir / "raw.json"

    def save_manifest(self, run_dir, artifacts):
        return run_dir / "manifest.csv"

    def write_audio_atomic(self, run_dir, filename, content):
        return run_dir / filename


def test_retrieves_and_hashes_recording() -> None:
    from datetime import UTC, datetime

    search = SearchWindow(Direction.INBOUND, "18475551212", datetime.now(UTC), datetime.now(UTC))
    result = RetrieveRecordings(Gateway(), Repository()).execute(search)
    artifact = result.artifacts[0]
    assert artifact.status is DownloadStatus.DOWNLOADED
    assert artifact.sha256
