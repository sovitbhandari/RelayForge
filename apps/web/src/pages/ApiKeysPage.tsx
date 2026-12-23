import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import type { ApiKey } from "../lib/types";

export function ApiKeysPage() {
  const { organizationId } = useAuth();
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [createdSecret, setCreatedSecret] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const query = useQuery({
    queryKey: ["api-keys", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<ApiKey[]>("/api/v1/api-keys"),
  });
  const createKey = useMutation({
    mutationFn: () =>
      apiFetch<ApiKey>("/api/v1/api-keys", {
        method: "POST",
        body: JSON.stringify({ name, role: "Viewer", scopes: ["organization.read"] }),
      }),
    onSuccess: async (created) => {
      setCreatedSecret(created.secret);
      setName("");
      setError(null);
      await queryClient.invalidateQueries({ queryKey: ["api-keys", organizationId] });
    },
    onError: (err) => setError(err instanceof RequestError ? err.message : "Unable to create API key."),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">API keys</h1>
      <Card>
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            createKey.mutate();
          }}
        >
          <div className="min-w-64 flex-1">
            <label className="mb-1 block text-sm">Key name</label>
            <Input value={name} onChange={(event) => setName(event.target.value)} />
          </div>
          <Button type="submit">Create key</Button>
        </form>
        {createdSecret && (
          <p className="mt-3 text-sm">
            Copy this secret now. It will not be shown again: <code>{createdSecret}</code>
          </p>
        )}
        {error && <p className="mt-2 text-sm text-[var(--danger)]">{error}</p>}
      </Card>
      <Card>
        <ul className="space-y-2 text-sm">
          {query.data?.map((key) => (
            <li key={key.id} className="flex justify-between border-b border-[var(--border)] py-2 last:border-0">
              <span>
                {key.name} · {key.key_prefix} · {key.role}
              </span>
              <span className="text-[var(--muted)]">{key.revoked_at ? "Revoked" : "Active"}</span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
