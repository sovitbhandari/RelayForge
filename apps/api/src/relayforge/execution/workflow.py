from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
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

RETRY = RetryPolicy(initial_interval=timedelta(seconds=1), maximum_interval=timedelta(seconds=10), maximum_attempts=5)
ACTIVITY_TIMEOUT = timedelta(seconds=30)


@workflow.defn(name="SupportInvestigationWorkflow")
class SupportInvestigationWorkflow:
    def __init__(self) -> None:
        self._decision: dict[str, Any] | None = None

    @workflow.signal
    def submit_decision(self, payload: dict[str, Any]) -> None:
        if self._decision is None:
            self._decision = payload

    @workflow.run
    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        started = await workflow.execute_activity(
            start_execution_activity,
            payload,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=RETRY,
        )
        execution_id = started["execution_id"]
        context_payload = {**payload, "execution_id": execution_id}
        try:
            ticket = await workflow.execute_activity(
                retrieve_ticket_activity,
                context_payload,
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            customer = await workflow.execute_activity(
                retrieve_customer_activity,
                {**context_payload, "customer_id": ticket["customer_id"]},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            query = f"{ticket.get('subject', '')} {ticket.get('body', '')}"
            documents = await workflow.execute_activity(
                search_knowledge_activity,
                {**context_payload, "query": query},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            incidents = await workflow.execute_activity(
                search_incidents_activity,
                {**context_payload, "query": query},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            investigation = await workflow.execute_activity(
                investigate_activity,
                {
                    **context_payload,
                    "context": {
                        "ticket": ticket,
                        "customer": customer,
                        "documents": documents,
                        "incidents": incidents,
                    },
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RetryPolicy(maximum_attempts=1),
            )
            approval = await workflow.execute_activity(
                create_approval_activity,
                {**context_payload, "investigation": investigation},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            timeout_seconds = int(payload.get("approval_timeout_seconds") or 86400)
            try:
                await workflow.wait_condition(
                    lambda: self._decision is not None,
                    timeout=timedelta(seconds=timeout_seconds),
                )
            except TimeoutError:
                await workflow.execute_activity(
                    finalize_execution_activity,
                    {
                        **context_payload,
                        "approval_id": approval["approval_id"],
                        "decision": "expired",
                        "status": "expired",
                        "output": investigation,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                    retry_policy=RETRY,
                )
                return {"status": "expired", "execution_id": execution_id}

            decision = self._decision or {}
            if decision.get("decision") != "approved":
                status = "rejected" if decision.get("decision") == "rejected" else "changes_requested"
                await workflow.execute_activity(
                    finalize_execution_activity,
                    {
                        **context_payload,
                        "approval_id": approval["approval_id"],
                        "decision": decision.get("decision") or "rejected",
                        "status": status,
                        "output": investigation,
                    },
                    start_to_close_timeout=ACTIVITY_TIMEOUT,
                    retry_policy=RETRY,
                )
                return {"status": status, "execution_id": execution_id}

            action = await workflow.execute_activity(
                execute_approved_action_activity,
                {
                    **context_payload,
                    "approval_id": approval["approval_id"],
                    "expected_params_hash": approval["action_params_hash"],
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            output = {**investigation, "action": action, "decision": "approved"}
            await workflow.execute_activity(
                finalize_execution_activity,
                {
                    **context_payload,
                    "approval_id": approval["approval_id"],
                    "decision": "approved",
                    "status": "succeeded",
                    "output": output,
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            return {"status": "succeeded", "execution_id": execution_id, "action": action}
        except Exception as exc:
            await workflow.execute_activity(
                fail_step_activity,
                {
                    **context_payload,
                    "step_key": "workflow",
                    "step_type": "workflow",
                    "error_detail": str(exc),
                },
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            await workflow.execute_activity(
                finalize_execution_activity,
                {**context_payload, "status": "failed", "error_detail": str(exc)},
                start_to_close_timeout=ACTIVITY_TIMEOUT,
                retry_policy=RETRY,
            )
            raise
