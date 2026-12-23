import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Card } from "../components/ui/card";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type Execution = {
  id: string;
  workflow_name: string | null;
  version: number | null;
  status: string;
  correlation_id: string;
  created_at: string | null;
};

export function ExecutionsPage() {
  const { organizationId } = useAuth();
  const query = useQuery({
    queryKey: ["executions", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<Execution[]>("/api/v1/executions"),
    refetchInterval: 2000,
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Workflow executions</h1>
      {query.isLoading && <p className="text-sm text-[var(--muted)]">Loading executions…</p>}
      {query.error && (
        <p className="text-sm text-[var(--danger)]">
          {query.error instanceof RequestError && query.error.status === 403
            ? "You do not have permission to view executions."
            : "Unable to load executions."}
        </p>
      )}
      {query.data?.length === 0 && <p className="text-sm text-[var(--muted)]">No executions have been recorded yet.</p>}
      {query.data && query.data.length > 0 && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-2 font-medium">Workflow</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium">Correlation</th>
                <th className="px-4 py-2 font-medium">Created</th>
              </tr>
            </thead>
            <tbody>
              {query.data.map((execution) => (
                <tr key={execution.id} className="border-b border-[var(--border)] last:border-0">
                  <td className="px-4 py-2">
                    <Link to={`/executions/${execution.id}`}>
                      {execution.workflow_name ?? "Workflow"} v{execution.version ?? "?"}
                    </Link>
                  </td>
                  <td className="px-4 py-2">{execution.status}</td>
                  <td className="px-4 py-2">{execution.correlation_id}</td>
                  <td className="px-4 py-2">{execution.created_at ? new Date(execution.created_at).toLocaleString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
