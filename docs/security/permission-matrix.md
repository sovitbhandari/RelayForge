# Permission matrix

Permissions are enforced on the server. The frontend may hide controls, but hiding is not authorization.

## Roles

| Role | Purpose |
| --- | --- |
| Owner | Full organization control, including ownership transfer and destructive administration |
| Administrator | Manage members, settings, integrations, and security configuration |
| Workflow Developer | Create and publish workflows, configure non-owner integrations as later phases allow |
| Operator | Run and inspect operational workflows, investigate exceptions |
| Approver | Review and decide approval requests |
| Viewer | Read permitted operational information |

A membership has exactly one system role in Phase 1. Custom roles may be added later without changing enforcement mechanics.

## Phase 1 permissions

| Permission | Owner | Administrator | Workflow Developer | Operator | Approver | Viewer |
| --- | --- | --- | --- | --- | --- | --- |
| `organization.read` | yes | yes | yes | yes | yes | yes |
| `organization.update` | yes | yes | no | no | no | no |
| `memberships.read` | yes | yes | yes | yes | yes | yes |
| `memberships.manage` | yes | yes | no | no | no | no |
| `roles.read` | yes | yes | yes | yes | yes | yes |
| `api_keys.read` | yes | yes | no | no | no | no |
| `api_keys.manage` | yes | yes | no | no | no | no |
| `service_accounts.manage` | yes | yes | no | no | no | no |
| `audit.read` | yes | yes | no | no | no | no |

## Phase 2 permissions

These permissions are granted as working capabilities for the implemented event, workflow, approval, document, and integration APIs.

| Permission | Owner | Administrator | Workflow Developer | Operator | Approver | Viewer |
| --- | --- | --- | --- | --- | --- | --- |
| `integrations.read` | yes | yes | yes | yes | yes | yes |
| `integrations.manage` | yes | yes | yes | no | no | no |
| `documents.read` | yes | yes | yes | yes | yes | yes |
| `documents.manage` | yes | yes | yes | no | no | no |
| `workflows.read` | yes | yes | yes | yes | yes | yes |
| `workflows.manage` | yes | yes | yes | no | no | no |
| `workflows.execute` | yes | yes | yes | yes | no | no |
| `executions.read` | yes | yes | yes | yes | yes | yes |
| `approvals.read` | yes | yes | yes | yes | yes | yes |
| `approvals.decide` | yes | yes | no | no | yes | no |
| `agents.execute` | yes | yes | yes | yes | no | no |
| `evaluations.read` | yes | yes | yes | yes | no | yes |
| `evaluations.manage` | yes | yes | yes | no | no | no |

## Rules

- Authorization is evaluated for the current organization context.
- An API key can exercise only the intersection of its scopes and the permissions of its bound role or service account.
- Approval decisions require `approvals.decide` and any policy-specific approver constraint.
- Tool invocation during agent execution requires the actor permission for that tool class plus policy approval.
- Cross-tenant access is denied even if the user holds an equivalent role in another organization.
