# ADR 0001: Use a layered architecture with explicit ports

## Status

Accepted

## Decision

Keep correlation logic independent from the RingCentral SDK and filesystem through application-layer protocols.

## Consequences

The project has more files than a single script, but core behavior is deterministic, testable, and replaceable. SDK changes remain localized to the infrastructure adapter.
