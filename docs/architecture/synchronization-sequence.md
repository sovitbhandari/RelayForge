# Synchronization sequence

```mermaid
sequenceDiagram
  participant U as Operator
  participant API as FastAPI
  participant DB as PostgreSQL
  participant D as Dispatcher
  participant T as Temporal
  participant W as Sync activity
  participant C as Connector
  U->>API: POST /integrations/{id}/sync
  API->>API: Authorize integrations.manage
  API->>DB: Insert pending sync job
  D->>DB: Claim pending jobs
  D->>T: Start SyncIntegrationWorkflow
  T->>W: run_sync_job_activity
  W->>DB: Set tenant context
  W->>C: Read page using checkpoint cursor
  W->>DB: Normalize, upsert, then advance checkpoint
  alt Page invalid or connector failure
    W->>DB: Mark job failed and keep last successful checkpoint
  else Page complete and no next cursor
    W->>DB: Mark job succeeded
  end
```

Checkpoints advance only after the corresponding page is stored. Exactly-once import is not claimed. Deduplication uses organization, integration, and source identifier.
