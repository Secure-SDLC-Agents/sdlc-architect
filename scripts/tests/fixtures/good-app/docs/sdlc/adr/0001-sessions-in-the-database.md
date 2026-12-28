# 1. Keep sessions in the database

- Status: accepted
- Date: 2026-12-02

## Context

A session must end at once after sign-out or a password change (SEC-004). There is one API process and one database.

## Options

- Random session tokens, stored as a hash in the database: one more read for each request; ending a session is one delete.
- Signed tokens that the API does not store: no read, but a stolen token works until it expires.

## Decision

Random tokens in the database.

## Consequences

Each request reads the session table, so it needs an index on the hash. A second API process would work without a change.
