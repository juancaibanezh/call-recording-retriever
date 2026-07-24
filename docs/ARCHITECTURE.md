# Architecture

## Goal

Keep RingCentral SDK details and filesystem concerns outside the domain and application logic so correlation and integrity behavior can be tested without network access.

## Layers

- **Domain:** phone normalization, exact matching, session-key extraction, correlation, and recording models.
- **Application:** orchestration through `RetrieveRecordings` and ports for call-log and persistence capabilities.
- **Infrastructure:** RingCentral SDK adapter, bounded retry policy, pagination, and atomic filesystem persistence.
- **Presentation:** Typer commands and Rich console output.

## Retrieval flow

1. Build an explicit timezone-aware search window.
2. Query call logs with the target phone number to obtain seed candidates.
3. Apply exact domain-level phone and direction matching.
4. Collect `sessionId` and `telephonySessionId` values from records and legs.
5. Query all detailed records in the same time window.
6. Correlate records using the session-key set.
7. Extract recording objects from parent records and legs.
8. Optionally download audio, hash content, and detect duplicates.
9. Persist raw records and a CSV manifest in an isolated run directory.

## Failure model

Permanent API failures fail the operation. Temporary 429/503 failures are retried with `Retry-After` support or bounded exponential backoff with jitter. Individual recording download failures are captured in the manifest so one bad segment does not erase evidence collected for the others.
