import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { Card } from "../components/ui/card";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type Step = {
  id: string;
  step_key: string;
  step_type: string;
  status: string;
  attempt: number;
  output: Record<string, unknown> | null;
  error_detail: string | null;
};

type ExecutionDetail = {
  id: string;
  workflow_name: string | null;
  version: number | null;
  status: string;
  correlation_id: string;
  error_detail: string | null;
  retry_count: number;
  output: Record<string, unknown> | null;
  steps: Step[];
};

export function ExecutionDetailPage() {
  const { executionId } = useParams();
  const { organizationId } = useAuth();
  const query = useQuery({
    queryKey: ["execution", organizationId, executionId],
    enabled: Boolean(organizationId && executionId),
    queryFn: () => apiFetch<ExecutionDetail>(`/api/v1/executions/${executionId}`),
    refetchInterval: 2000,
  });

  if (query.isLoading) {
    return <p className="text-sm text-[var(--muted)]">Loading execution…</p>;
  }
  if (query.error) {
    const denied = query.error instanceof RequestError && (query.error.status === 403 || query.error.status === 404);
    return <p className="text-sm text-[var(--danger)]">{denied ? "Execution not found or not permitted." : "Unable to load execution."}</p>;
  }
  if (!query.data) {
    return <p className="text-sm text-[var(--muted)]">Execution not found.</p>;
  }

  const recommendation = query.data.output;

  return (
    <div className="space-y-4">
      <div>
        <Link to="/executions" className="text-sm text-[var(--muted)]">
          Back to executions
        </Link>
        <h1 className="text-xl font-semibold">
          {query.data.workflow_name} v{query.data.version}
        </h1>
        <p className="text-sm text-[var(--muted)]">
          Status {query.data.status}. Correlation {query.data.correlation_id}. Retries {query.data.retry_count}.
        </p>
      </div>
      {query.data.error_detail && <p className="text-sm text-[var(--danger)]">{query.data.error_detail}</p>}
      <Card>
        <h2 className="text-sm font-medium">Step timeline</h2>
        {query.data.steps.length === 0 && <p className="mt-2 text-sm text-[var(--muted)]">No steps recorded yet.</p>}
        <ol className="mt-3 space-y-3">
          {query.data.steps.map((step) => (
            <li key={step.id} className="border-b border-[var(--border)] pb-3 last:border-0">
              <div className="text-sm font-medium">
                {step.step_key} · {step.status} · attempt {step.attempt}
              </div>
              <div className="text-xs text-[var(--muted)]">{step.step_type}</div>
              {step.error_detail && <p className="mt-1 text-sm text-[var(--danger)]">{step.error_detail}</p>}
              {step.output && (
                <pre className="mt-2 overflow-x-auto rounded bg-[var(--surface-2)] p-2 text-xs">
                  {JSON.stringify(step.output, null, 2)}
                </pre>
              )}
            </li>
          ))}
        </ol>
      </Card>
      {recommendation && (
        <Card>
          <h2 className="text-sm font-medium">Recommendation and evidence</h2>
          <pre className="mt-2 overflow-x-auto rounded bg-[var(--surface-2)] p-2 text-xs">
            {JSON.stringify(recommendation, null, 2)}
          </pre>
        </Card>
      )}
    </div>
  );
}
