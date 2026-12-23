# ADR 0010: Deployment models

## Context

RelayForge must support a managed multi-tenant environment and a customer-owned installation. The project must not automatically provision paid cloud resources or over-claim portability.

## Decision

Develop locally with Docker Compose. Prepare modular Terraform for AWS ECS Fargate, RDS, S3, Secrets Manager, and an ALB. Support Terraform validation without apply. Document customer-owned deployment only for environments that are implemented and tested. Choose a production Temporal strategy separately from local Temporal.

## Alternatives considered

- Kubernetes as the first deployment target
- Cloud-only development
- Claiming customer-owned portability before any non-local deployment exists

## Benefits

- Reviewers can run the system locally
- Infrastructure remains inspectable
- Cost and limitation documentation stays honest

## Trade-offs

- Compose is not a production topology
- AWS is the first cloud target, not a universal runtime claim

## Consequences

Production deployment requires explicit authorization. Local development Temporal is not production infrastructure. Live deployment is verified only if performed.
