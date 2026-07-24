# Call Recording Retriever

A production-oriented command-line tool for locating, correlating, downloading, and auditing RingCentral call-recording segments.

It starts from a phone number, direction, and time window; identifies seed call-log records; correlates the complete call session through `sessionId` and `telephonySessionId`; discovers recording objects at both record and leg level; downloads audio atomically; calculates SHA-256 hashes; and writes an auditable manifest.

## Why this exists

A single customer interaction may be represented by several call-log records and legs. Retrieving only the first visible recording can produce an incomplete picture. This tool treats session correlation and recording integrity as first-class concerns.

## Features

- Exact normalized phone matching rather than substring matching
- Full-day or approximate-time searches using IANA timezones
- Correlation through record- and leg-level session identifiers
- Pagination across RingCentral call logs
- Retry handling for rate limits and temporary service failures
- Atomic audio writes
- SHA-256 integrity hashes and duplicate detection
- Dry-run inspection mode
- CSV manifest and raw JSON evidence
- Manifest verification command
- Privacy-safe defaults that keep output out of Git

## Architecture

```text
Presentation (Typer CLI)
        ↓
Application use cases and ports
        ↓
Domain correlation and models
        ↓
Infrastructure adapters (RingCentral SDK + filesystem)
```

See [Architecture](docs/ARCHITECTURE.md) and the [ADRs](docs/adr/).

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

Populate `.env` with a RingCentral application and JWT credentials.

## Usage

```bash
call-recording-retriever config-check
```

```bash
call-recording-retriever retrieve \
  --direction inbound \
  --phone "+1 847 555 1212" \
  --date 2026-07-24 \
  --time 14:30 \
  --window 45 \
  --timezone America/Chicago
```

Inspect without downloading audio:

```bash
call-recording-retriever retrieve \
  --direction outbound \
  --phone "+1 312 555 0100" \
  --date 2026-07-24 \
  --timezone America/Chicago \
  --dry-run
```

Verify a run:

```bash
call-recording-retriever verify data/20260724T193000Z/manifest.csv
```

## Privacy and compliance

Call metadata and recordings may contain personal, confidential, or regulated information. Use this software only with authorization and in accordance with applicable law, organizational policy, consent requirements, retention rules, and RingCentral terms. Generated recordings, manifests, and raw call logs are ignored by Git by default.

## Development

```bash
ruff check .
ruff format --check .
mypy src
pytest
```

## Status

`v0.1.0` is an initial public release. See the [roadmap](docs/ROADMAP.md).

## License

MIT
