# RelayForge API

The API exposes versioned REST endpoints under `/api/v1`.

Interactive OpenAPI documentation is available at `/docs` when the API is running.

## Authentication

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

Access tokens are short-lived JWTs. Refresh tokens rotate on use. Reuse of a revoked refresh token revokes the token family.

The web application uses `X-Auth-Mode: cookie`. Login then sets HttpOnly `rf_refresh` and readable `rf_csrf`. Cookie refresh requires `X-CSRF-Token`. API clients may omit that header and send `refresh_token` in JSON.

## Tenancy

Authenticated requests that operate on tenant data must send `X-Organization-Id`. The server verifies membership before applying organization context.

## Endpoint groups

- `/api/v1/organizations`
- `/api/v1/memberships`
- `/api/v1/roles`
- `/api/v1/api-keys`
- `/api/v1/service-accounts`
- `/api/v1/audit`
- `/api/v1/overview`
- `/api/v1/events`
- `/api/v1/support/tickets`
- `/api/v1/workflows`
- `/api/v1/executions`
- `/api/v1/approvals`
- `/api/v1/documents`
- `/api/v1/connectors`
- `/api/v1/credentials`
- `/api/v1/integrations`
- `/api/v1/sync-jobs`
- `/health`
- `/ready`

Ticket and integration responses label the Northstar support API as simulated. Integration records start in `configured` and become `connected` or `simulated` only after a successful connection test. Credential secrets are accepted on write and omitted from later reads.

Error responses use a consistent envelope:

```json
{
  "error": {
    "code": "forbidden",
    "message": "You do not have permission to perform this action.",
    "request_id": "..."
  }
}
```
