# ADR 0002: Use exact normalized phone matching

## Status

Accepted

## Context

Substring matching can associate a call with the wrong party when one normalized number appears inside another.

## Decision

Normalize both values and require exact equality.

## Consequences

False positives are reduced. International-number handling remains intentionally conservative and can later be replaced by a dedicated numbering library.
