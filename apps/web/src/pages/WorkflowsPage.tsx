import { useQuery } from "@tanstack/react-query";
import { Card } from "../components/ui/card";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type WorkflowDefinition = {
  id: string;
  workflow_key: string;
  name: string;
  status: string;
  latest_version: number | null;
  versions: Array<{ version: number; status: string; definition: { steps: Array<{ id: string; type: string }> } }>;
};

export function WorkflowsPage() {
  const { organizationId } = useAuth();
  const query = useQuery({
    queryKey: ["workflows", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<WorkflowDefinition[]>("/api/v1/workflows"),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Workflow definitions</h1>
      {query.isLoading && <p className="text-sm text-[var(--muted)]">Loading workflows…</p>}
      {query.error && (
        <p className="text-sm text-[var(--danger)]">
          {query.error instanceof RequestError && query.error.status === 403
            ? "You do not have permission to view workflows."
            : "Unable to load workflows."}
        </p>
      )}
      {query.data?.length === 0 && <p className="text-sm text-[var(--muted)]">No workflow definitions exist for this organization.</p>}
      {query.data?.map((workflow) => (
        <Card key={workflow.id}>
          <h2 className="text-sm font-medium">
            {workflow.name} · {workflow.workflow_key}
          </h2>
          <p className="text-sm text-[var(--muted)]">
            Status {workflow.status}. Latest version {workflow.latest_version ?? "none"}.
          </p>
          {workflow.versions.map((version) => (
            <div key={version.version} className="mt-3">
              <div className="text-xs uppercase tracking-wide text-[var(--muted)]">
                Version {version.version} · {version.status}
              </div>
              <ol className="mt-2 list-decimal pl-5 text-sm">
                {version.definition.steps.map((step) => (
                  <li key={step.id}>
                    {step.id} · {step.type}
                  </li>
                ))}
              </ol>
            </div>
          ))}
        </Card>
      ))}
    </div>
  );
}
