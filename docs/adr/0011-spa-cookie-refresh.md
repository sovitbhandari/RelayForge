# ADR 0011: SPA refresh tokens in HttpOnly cookies

## Context

Phase 1 stored access and refresh tokens in `sessionStorage`. Any XSS on the SPA origin could exfiltrate a long-lived refresh token. The independent Phase 1 review treated that as a high-severity issue.

## Decision

Keep the short-lived access token in SPA memory. Store the refresh token in an HttpOnly `rf_refresh` cookie scoped to `/api/v1/auth`. Issue a readable `rf_csrf` cookie and require `X-CSRF-Token` on cookie-based refresh and logout. Continue to accept JSON refresh tokens for API clients and tests. When `X-Auth-Mode: cookie` is sent, omit the refresh token from JSON responses.

CSRF controls:

- `SameSite=Lax`
- Double-submit CSRF cookie and header
- CORS limited to configured web origins with credentials
- Refresh cookie path restricted to auth endpoints

## Alternatives considered

- Continue storing refresh tokens in `sessionStorage`
- Store both tokens in HttpOnly cookies and drop bearer access tokens
- SameSite=Strict only, without a CSRF token

## Benefits

- Refresh tokens are unavailable to JavaScript
- XSS can still abuse an in-memory access token during an active page session, but cannot persist that theft through a stolen refresh token from storage
- API clients remain usable without cookies

## Trade-offs

- Cookie auth requires CSRF handling
- Local HTTP development cannot set `Secure`; production mode must
- Cross-site SPA hosting would need a tighter cookie strategy than the current same-site local setup

## Consequences

`sessionStorage` may still hold the selected organization ID. It must not hold access or refresh tokens.
