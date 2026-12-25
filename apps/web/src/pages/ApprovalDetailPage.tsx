import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type Approval = {
  id: string;
  execution_id: string;
  action_type: string;
  action_params: Record<string, unknown>;
  target_resource: string;
  evidence: Array<{ title: string; excerpt: string; source_type: string; source_id: string }>;
  explanation: string;
  risk_classification: string;
  status: string;
  expires_at: string;
  comment: string | null;
};

export function ApprovalDetailPage() {
  const { approvalId } = useParams();
  const { organizationId } = useAuth();
  const queryClient = useQueryClient();
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);
  const query = useQuery({
    queryKey: ["approval", organizationId, approvalId],
    enabled: Boolean(organizationId && approvalId),
    queryFn: () => apiFetch<Approval>(`/api/v1/approvals/${approvalId}`),
  });
  const decide = useMutation({
    mutationFn: (decision: "approve" | "reject") =>
      apiFetch<Approval>(`/api/v1/approvals/${approvalId}/${decision}`, {
        method: "POST",
        body: JSON.stringify({ comment, action_params: query.data?.action_params }),
      }),
    onSuccess: async () => {
      setError(null);
      await queryClient.invalidateQueries({ queryKey: ["approval", organizationId, approvalId] });
      await queryClient.invalidateQueries({ queryKey: ["approvals", organizationId] });
    },
    onError: (err) => setError(err instanceof RequestError ? err.message : "Unable to record decision."),
  });

  if (query.isLoading) {
    return <p className="text-sm text-[var(--muted)]">Loading approval…</p>;
  }
  if (query.error || !query.data) {
    return <p className="text-sm text-[var(--danger)]">Approval not found or not permitted.</p>;
  }

  return (
    <div className="space-y-4">
      <Link to="/approvals" className="text-sm text-[var(--muted)]">
        Back to inbox
      </Link>
      <h1 className="text-xl font-semibold">Approval detail</h1>
      <Card>
        <p className="text-sm">
          {query.data.action_type} on {query.data.target_resource}
        </p>
        <p className="text-sm text-[var(--muted)]">
          Status {query.data.status}. Risk {query.data.risk_classification}. Expires {new Date(query.data.expires_at).toLocaleString()}.
        </p>
        <p className="mt-3 text-sm">{query.data.explanation}</p>
        <pre className="mt-3 overflow-x-auto rounded bg-[var(--surface-2)] p-2 text-xs">
          {JSON.stringify(query.data.action_params, null, 2)}
        </pre>
      </Card>
      <Card>
        <h2 className="text-sm font-medium">Supporting evidence</h2>
        {query.data.evidence.length === 0 && <p className="mt-2 text-sm text-[var(--muted)]">No evidence was attached.</p>}
        <ul className="mt-2 space-y-2 text-sm">
          {query.data.evidence.map((item) => (
            <li key={`${item.source_type}-${item.source_id}`}>
              <div className="font-medium">
                {item.title} · {item.source_type}
              </div>
              <div className="text-[var(--muted)]">{item.excerpt}</div>
            </li>
          ))}
        </ul>
      </Card>
      {query.data.status === "pending" && (
        <Card>
          <label className="mb-1 block text-sm">Comment</label>
          <textarea
            className="w-full rounded-md border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm"
            value={comment}
            onChange={(event) => setComment(event.target.value)}
          />
          <div className="mt-3 flex gap-2">
            <Button data-testid="approve-action" onClick={() => decide.mutate("approve")} disabled={decide.isPending}>
              Approve
            </Button>
            <Button
              variant="danger"
              data-testid="reject-action"
              onClick={() => decide.mutate("reject")}
              disabled={decide.isPending}
            >
              Reject
            </Button>
          </div>
          {error && <p className="mt-2 text-sm text-[var(--danger)]">{error}</p>}
        </Card>
      )}
      <Link to={`/executions/${query.data.execution_id}`} className="text-sm">
        View execution
      </Link>
    </div>
  );
}
