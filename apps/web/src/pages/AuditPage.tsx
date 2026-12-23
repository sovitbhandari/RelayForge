import { useQuery } from "@tanstack/react-query";
import { Card } from "../components/ui/card";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import type { AuditRecord } from "../lib/types";

type AuditPageResponse = {
  items: AuditRecord[];
  total: number;
};

export function AuditPage() {
  const { organizationId } = useAuth();
  const query = useQuery({
    queryKey: ["audit", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<AuditPageResponse>("/api/v1/audit"),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Audit log</h1>
      {query.error && <p className="text-sm text-[var(--danger)]">You may not have permission to read audit records.</p>}
      <Card className="overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[var(--border)] text-[var(--muted)]">
            <tr>
              <th className="px-4 py-2 font-medium">Time</th>
              <th className="px-4 py-2 font-medium">Action</th>
              <th className="px-4 py-2 font-medium">Outcome</th>
              <th className="px-4 py-2 font-medium">Resource</th>
            </tr>
          </thead>
          <tbody>
            {query.data?.items.map((record) => (
              <tr key={record.id} className="border-b border-[var(--border)] last:border-0">
                <td className="px-4 py-2">{new Date(record.created_at).toLocaleString()}</td>
                <td className="px-4 py-2">{record.action}</td>
                <td className="px-4 py-2">{record.outcome}</td>
                <td className="px-4 py-2">
                  {record.resource_type}
                  {record.resource_id ? `:${record.resource_id}` : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
