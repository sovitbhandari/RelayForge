import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Card } from "../components/ui/card";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type Approval = {
  id: string;
  action_type: string;
  target_resource: string;
  status: string;
  risk_classification: string;
  expires_at: string;
};

export function ApprovalsPage() {
  const { organizationId } = useAuth();
  const query = useQuery({
    queryKey: ["approvals", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<Approval[]>("/api/v1/approvals"),
    refetchInterval: 2000,
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Approval inbox</h1>
      {query.isLoading && <p className="text-sm text-[var(--muted)]">Loading approvals…</p>}
      {query.error && (
        <p className="text-sm text-[var(--danger)]">
          {query.error instanceof RequestError && query.error.status === 403
            ? "You do not have permission to view approvals."
            : "Unable to load approvals."}
        </p>
      )}
      {query.data?.length === 0 && <p className="text-sm text-[var(--muted)]">No approval requests are waiting.</p>}
      {query.data && query.data.length > 0 && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-2 font-medium">Action</th>
                <th className="px-4 py-2 font-medium">Target</th>
                <th className="px-4 py-2 font-medium">Risk</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium">Expires</th>
              </tr>
            </thead>
            <tbody>
              {query.data.map((approval) => (
                <tr key={approval.id} className="border-b border-[var(--border)] last:border-0">
                  <td className="px-4 py-2">
                    <Link data-testid="approval-link" to={`/approvals/${approval.id}`}>
                      {approval.action_type}
                    </Link>
                  </td>
                  <td className="px-4 py-2">{approval.target_resource}</td>
                  <td className="px-4 py-2">{approval.risk_classification}</td>
                  <td className="px-4 py-2">{approval.status}</td>
                  <td className="px-4 py-2">{new Date(approval.expires_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
