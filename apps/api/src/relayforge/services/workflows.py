from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from relayforge.errors import AppError
from relayforge.models import StepExecution, WorkflowDefinition, WorkflowExecution, WorkflowVersion


def list_definitions(session: Session, organization_id: UUID) -> list[dict[str, object]]:
    definitions = session.scalars(
        select(WorkflowDefinition)
        .options(joinedload(WorkflowDefinition.versions))
        .where(WorkflowDefinition.organization_id == organization_id)
        .order_by(WorkflowDefinition.created_at)
    ).unique().all()
    results: list[dict[str, object]] = []
    for definition in definitions:
        versions = sorted(definition.versions, key=lambda item: item.version)
        latest = versions[-1] if versions else None
        results.append(
            {
                "id": str(definition.id),
                "workflow_key": definition.workflow_key,
                "name": definition.name,
                "status": definition.status,
                "latest_version": latest.version if latest else None,
                "versions": [
                    {
                        "id": str(version.id),
                        "version": version.version,
                        "status": version.status,
                        "schema_version": version.schema_version,
                        "definition": version.definition,
                        "published_at": version.published_at.isoformat() if version.published_at else None,
                    }
                    for version in versions
                ],
            }
        )
    return results


def get_definition(session: Session, organization_id: UUID, definition_id: UUID) -> dict[str, object]:
    definition = session.scalar(
        select(WorkflowDefinition)
        .options(joinedload(WorkflowDefinition.versions))
        .where(WorkflowDefinition.id == definition_id, WorkflowDefinition.organization_id == organization_id)
    )
    if definition is None:
        raise AppError("not_found", "Workflow definition not found.", 404)
    return list_definitions(session, organization_id)[
        [item["id"] for item in list_definitions(session, organization_id)].index(str(definition.id))
    ]


def list_executions(session: Session, organization_id: UUID) -> list[dict[str, object]]:
    executions = session.scalars(
        select(WorkflowExecution)
        .where(WorkflowExecution.organization_id == organization_id)
        .order_by(WorkflowExecution.created_at.desc())
    ).all()
    return [_execution_summary(session, execution) for execution in executions]


def get_execution(session: Session, organization_id: UUID, execution_id: UUID) -> dict[str, object]:
    execution = session.scalar(
        select(WorkflowExecution).where(
            WorkflowExecution.id == execution_id,
            WorkflowExecution.organization_id == organization_id,
        )
    )
    if execution is None:
        raise AppError("not_found", "Workflow execution not found.", 404)
    summary = _execution_summary(session, execution)
    steps = session.scalars(
        select(StepExecution)
        .where(StepExecution.execution_id == execution.id, StepExecution.organization_id == organization_id)
        .order_by(StepExecution.created_at)
    ).all()
    summary["steps"] = [
        {
            "id": str(step.id),
            "step_key": step.step_key,
            "step_type": step.step_type,
            "status": step.status,
            "attempt": step.attempt,
            "input": step.input_json,
            "output": step.output_json,
            "error_detail": step.error_detail,
            "started_at": step.started_at.isoformat() if step.started_at else None,
            "completed_at": step.completed_at.isoformat() if step.completed_at else None,
        }
        for step in steps
    ]
    summary["input"] = execution.input_json
    summary["output"] = execution.output_json
    summary["error_detail"] = execution.error_detail
    summary["retry_count"] = execution.retry_count
    return summary


def _execution_summary(session: Session, execution: WorkflowExecution) -> dict[str, object]:
    definition = session.get(WorkflowDefinition, execution.definition_id)
    version = session.get(WorkflowVersion, execution.version_id)
    return {
        "id": str(execution.id),
        "organization_id": str(execution.organization_id),
        "workflow_key": definition.workflow_key if definition else None,
        "workflow_name": definition.name if definition else None,
        "version": version.version if version else None,
        "status": execution.status,
        "correlation_id": execution.correlation_id,
        "temporal_workflow_id": execution.temporal_workflow_id,
        "event_id": str(execution.event_id) if execution.event_id else None,
        "started_at": execution.started_at.isoformat() if execution.started_at else None,
        "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
        "created_at": execution.created_at.isoformat() if execution.created_at else None,
    }
