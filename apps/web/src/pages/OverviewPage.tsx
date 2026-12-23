import { useQuery } from "@tanstack/react-query";
import { Card } from "../components/ui/card";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import type { Overview } from "../lib/types";

export function OverviewPage() {
  const { organizationId, organizations } = useAuth();
  const current = organizations.find((org) => org.id === organizationId);
  const query = useQuery({
    queryKey: ["overview", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<Overview>("/api/v1/overview"),
  });

  if (!organizationId) {
    return (
      <Card>
        <h1 className="text-lg font-semibold">No organization selected</h1>
        <p className="mt-2 text-sm text-[var(--muted)]">Create an organization to continue.</p>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Operations overview</h1>
        <p className="text-sm text-[var(--muted)]">
          {current?.name}. Figures below come from the API. Simulated integrations are labeled on the integrations page.
        </p>
      </div>
      {query.isLoading && <p className="text-sm text-[var(--muted)]">Loading overview…</p>}
      {query.error && <p className="text-sm text-[var(--danger)]">Unable to load overview.</p>}
      {query.data && (
        <div className="grid gap-4 md:grid-cols-3">
          <Metric label="Active members" value={query.data.member_count} />
          <Metric label="Active API keys" value={query.data.active_api_key_count} />
          <Metric label="Audit records" value={query.data.audit_record_count} />
          <Metric label="Workflow executions" value={query.data.workflow_executions ?? 0} />
          <Metric label="Pending approvals" value={query.data.pending_approvals ?? 0} />
          <Unavailable label="AI usage" />
        </div>
      )}
      {query.data && (
        <Card>
          <h2 className="text-sm font-medium">Notes</h2>
          <ul className="mt-2 list-disc pl-5 text-sm text-[var(--muted)]">
            {query.data.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <Card>
      <div className="text-xs uppercase tracking-wide text-[var(--muted)]">{label}</div>
      <div className="mt-2 text-2xl font-semibold">{value}</div>
    </Card>
  );
}

function Unavailable({ label }: { label: string }) {
  return (
    <Card>
      <div className="text-xs uppercase tracking-wide text-[var(--muted)]">{label}</div>
      <div className="mt-2 text-sm text-[var(--muted)]">Unavailable for the deterministic mock provider</div>
    </Card>
  );
}
