from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from relayforge.execution.sync_activities import run_sync_job_activity


@workflow.defn(name="SyncIntegrationWorkflow")
class SyncIntegrationWorkflow:
    @workflow.run
    async def run(self, payload: dict[str, str]) -> dict[str, object]:
        return await workflow.execute_activity(
            run_sync_job_activity,
            payload,
            start_to_close_timeout=timedelta(seconds=60),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
