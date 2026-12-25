import asyncio
from concurrent.futures import ThreadPoolExecutor

from temporalio.client import Client
from temporalio.worker import Worker

from relayforge.config import get_settings
from relayforge.execution.activities import (
    create_approval_activity,
    execute_approved_action_activity,
    fail_step_activity,
    finalize_execution_activity,
    investigate_activity,
    retrieve_customer_activity,
    retrieve_ticket_activity,
    search_incidents_activity,
    search_knowledge_activity,
    start_execution_activity,
)
from relayforge.execution.dispatcher import run_dispatcher_loop
from relayforge.execution.sync_activities import run_sync_job_activity
from relayforge.execution.sync_workflow import SyncIntegrationWorkflow
from relayforge.execution.workflow import SupportInvestigationWorkflow


async def run() -> None:
    settings = get_settings()
    client = await Client.connect(settings.temporal_address, namespace=settings.temporal_namespace)
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[SupportInvestigationWorkflow, SyncIntegrationWorkflow],
        activity_executor=ThreadPoolExecutor(max_workers=8),
        activities=[
            start_execution_activity,
            retrieve_ticket_activity,
            retrieve_customer_activity,
            search_knowledge_activity,
            search_incidents_activity,
            investigate_activity,
            create_approval_activity,
            execute_approved_action_activity,
            finalize_execution_activity,
            fail_step_activity,
            run_sync_job_activity,
        ],
    )
    dispatcher = asyncio.create_task(run_dispatcher_loop())
    try:
        await worker.run()
    finally:
        dispatcher.cancel()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
