# RelayForge web application

React and TypeScript operator console for authentication, organization administration, tickets, workflows, executions, approvals, knowledge documents, and integration status.

The application talks to the FastAPI control plane. Access tokens stay in memory. Refresh uses an HttpOnly cookie plus CSRF double-submit protection.

## Commands

```
npm install
npm run lint
npm run typecheck
npm test -- --run
npm run build
npm run test:e2e
```

From the repository root, `make setup` and `make dev` start the full local stack.
