# Customer discovery template

Use this template for every customer implementation. Store completed documents in `customers/<customer-id>/`.

If the customer is fictional or the engagement is synthetic, mark every section with:

> Hypothetical discovery. This is not a record of a real customer interview or verified customer feedback.

## 1. Customer profile

- Organization name
- Industry
- Operating regions
- Primary users of RelayForge
- Deployment preference: managed or customer-owned
- Environments required

## 2. Business problem

- Which operational problems consume the most employee time?
- What is the current cost of delay, error, or rework?
- What constitutes a successful outcome?
- How will the customer measure improvement?

Separate stated customer requirements from engineering assumptions.

## 3. Stakeholder personas

For each persona: goals, decisions they make, systems they use, approval authority, and information they must not see.

## 4. Existing operational workflow

- Trigger
- Manual steps
- Systems consulted
- Handoffs
- Exception paths
- Current SLA or urgency rules

## 5. Baseline measurement methodology

- Current handle time definition
- Sample size and time window
- What will be measured automatically versus estimated
- What will not be claimed

## 6. Integration inventory

For each system: purpose, owner, auth method, read/write needs, rate limits, failure behavior, and whether a live or simulated connector will be used first.

## 7. Data mapping

Source fields, normalized fields, missing-field behavior, identifier strategy, and provenance requirements.

## 8. Security requirements

- Which decisions are deterministic?
- Which decisions require human judgment?
- Which external actions are sensitive?
- What permissions exist today?
- Data residency, retention, and access constraints
- What happens when external systems fail?

## 9. Business rules

Deterministic rules, escalation thresholds, and approval policies.

## 10. Workflow definition

Trigger, steps, human gates, notifications, and terminal outcomes.

## 11. Acceptance criteria

Customer-visible outcomes and engineering checks.

## 12. Deployment configuration

Environment variables, network access, credentials, and bootstrap steps.

## 13. Evaluation dataset

Scenario list, expected classifications, evidence, acceptable actions, and escalation requirements.

## 14. Implementation decisions

Choices, alternatives, and consequences.

## 15. Operational runbook

Failure handling, replay, credential rotation, and support ownership.
