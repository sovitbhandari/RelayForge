import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import type { Organization } from "../lib/types";

export function SettingsPage() {
  const { organizations, organizationId, refreshOrganizations } = useAuth();
  const current = organizations.find((org) => org.id === organizationId);
  const [name, setName] = useState(current?.name ?? "");
  const [error, setError] = useState<string | null>(null);
  const queryClient = useQueryClient();
  const update = useMutation({
    mutationFn: () =>
      apiFetch<Organization>(`/api/v1/organizations/${organizationId}`, {
        method: "PATCH",
        body: JSON.stringify({ name }),
      }),
    onSuccess: async () => {
      setError(null);
      await refreshOrganizations();
      await queryClient.invalidateQueries();
    },
    onError: (err) => setError(err instanceof RequestError ? err.message : "Unable to update organization."),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Organization settings</h1>
      <Card>
        <label className="mb-1 block text-sm">Name</label>
        <Input value={name} onChange={(event) => setName(event.target.value)} />
        <p className="mt-2 text-sm text-[var(--muted)]">Slug: {current?.slug}</p>
        {error && <p className="mt-2 text-sm text-[var(--danger)]">{error}</p>}
        <Button className="mt-4" onClick={() => update.mutate()}>
          Save
        </Button>
      </Card>
      <p className="text-sm">
        <Link to="/organizations/new">Create another organization</Link>
      </p>
    </div>
  );
}
