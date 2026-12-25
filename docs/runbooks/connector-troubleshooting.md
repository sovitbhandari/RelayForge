# Connector troubleshooting runbook

## Integration stays `configured`

The record exists, but no successful connection test has run. Create does not imply connected.

## `auth_failed`

The provider rejected credentials. Rotate the credential reference, then re-test. Confirm the secret is not present in API responses.

## `rate_limited`

Honor `Retry-After`. Do not increase concurrency. Check connector metrics for repeated 429 outcomes.

## `ssrf_blocked`

The destination resolved to a private, loopback, metadata, or otherwise disallowed address. Local fixtures must be on `CONNECTOR_DEV_ALLOWLIST`. Do not disable SSRF globally.

## Synchronization failed

Inspect the job error, last checkpoint, and invalid records. Checkpoints do not advance past a failed page. Fix the mapping or source data, then start a new job.

## Simulated versus live

If `verified_live` is false, the last successful test was against a fixture, a simulated Northstar API, or a non-live endpoint. Do not report that result as a live provider verification.

## Live verification blocked

Run `make verify-live`. Missing GitHub or Slack credentials are an explicit limitation, not a passing live test.
