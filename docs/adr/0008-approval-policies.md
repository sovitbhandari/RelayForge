# ADR 0008: Approval policies

## Context

Sensitive external actions, especially customer-facing communication, must be reviewable. Model recommendations are not authorization.

## Decision

Route sensitive actions through approval requests that include exact parameters, evidence, risk, required permissions, and expiration. Resume workflows with Temporal signals. Revalidate approval, policy, scope, and parameters immediately before execution. Bind approvals to immutable or versioned parameters.

## Alternatives considered

- Auto-execute high-confidence model recommendations
- Approval as a UI-only flag
- Post-hoc review after the side effect

## Benefits

- Human control over sensitive writes
- Inspectable evidence
- Protection against parameter swapping after approval

## Trade-offs

- Added latency while waiting for approvers
- Concurrent approve/reject decisions must be serialized

## Consequences

Repeated approval submissions cannot duplicate side effects. Rejected or expired approvals do not execute the action.
