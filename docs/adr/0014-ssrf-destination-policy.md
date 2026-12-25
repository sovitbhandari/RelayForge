# ADR 0014: SSRF destination policy for configurable connectors

## Context

The generic REST connector accepts operator-supplied URLs. Those requests can reach cloud metadata services, private networks, or redirected destinations.

## Decision

Allow only `http` and `https`. Reject embedded credentials. Resolve hostnames and block loopback, link-local, private, multicast, and metadata addresses unless a narrowly scoped development allowlist explicitly permits a simulation host and port. Re-validate every redirect. Do not disable SSRF protection globally for local testing.

Development allowlisting is limited to configured simulation endpoints such as the local Northstar, GitHub, Slack, and REST fixtures, plus the local customer PostgreSQL fixture.

Requests are pinned to a resolved address and re-resolved immediately before each attempt. Redirects to a different host drop authorization headers.

## Alternatives considered

- Disable SSRF checks when `RELAYFORGE_ENV=development`
- Allow all private addresses for convenience
- Follow redirects automatically without re-checking the destination

## Consequences

Local demos can reach labeled simulation services. Arbitrary internal URLs remain blocked. DNS rebinding is mitigated by resolving and checking addresses immediately before each request; the resolved address set is not trusted across redirects.
