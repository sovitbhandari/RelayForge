# GitHub integration setup

GitHub support is read-only in Phase 3.

## Development application

1. Create a fine-grained personal access token or GitHub App installation token.
2. Grant only the minimum read permissions needed: metadata, contents, and issues for the authorized repositories.
3. Do not grant repository write, administration, or organization-wide permissions.
4. Store the token as a RelayForge credential reference. Do not paste it into integration configuration.

## RelayForge configuration

```json
{
  "api_base_url": "https://api.github.com",
  "owner": "your-org",
  "repo": "your-repo"
}
```

Create the integration, attach the credential, then run a connection test. A connection is marked live-verified only after a successful test against `https://api.github.com`.

## Local contract tests

Without live credentials, point `api_base_url` at `http://localhost:8090/github` and use a fixture bearer token. Those tests are simulated and must not be reported as live verification.

## Live verification

```
export RELAYFORGE_GITHUB_TOKEN=...
export RELAYFORGE_GITHUB_OWNER=...
export RELAYFORGE_GITHUB_REPO=...
make verify-live
```

If credentials are absent, the command exits with a documented blocker. It does not invent success.
