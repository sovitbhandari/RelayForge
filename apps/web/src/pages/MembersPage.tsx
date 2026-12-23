import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import type { Membership } from "../lib/types";

const ROLES = ["Owner", "Administrator", "Workflow Developer", "Operator", "Approver", "Viewer"];

export function MembersPage() {
  const { organizationId } = useAuth();
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("Viewer");
  const [error, setError] = useState<string | null>(null);
  const query = useQuery({
    queryKey: ["memberships", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<Membership[]>("/api/v1/memberships"),
  });
  const addMember = useMutation({
    mutationFn: () =>
      apiFetch<Membership>("/api/v1/memberships", {
        method: "POST",
        body: JSON.stringify({ email, role }),
      }),
    onSuccess: async () => {
      setEmail("");
      setError(null);
      await queryClient.invalidateQueries({ queryKey: ["memberships", organizationId] });
    },
    onError: (err) => setError(err instanceof RequestError ? err.message : "Unable to add member."),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Team members</h1>
      <Card>
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            addMember.mutate();
          }}
        >
          <div className="min-w-64 flex-1">
            <label className="mb-1 block text-sm">Email of existing user</label>
            <Input value={email} onChange={(event) => setEmail(event.target.value)} />
          </div>
          <div>
            <label className="mb-1 block text-sm">Role</label>
            <select
              className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2 py-2 text-sm"
              value={role}
              onChange={(event) => setRole(event.target.value)}
            >
              {ROLES.map((item) => (
                <option key={item}>{item}</option>
              ))}
            </select>
          </div>
          <Button type="submit">Add member</Button>
        </form>
        {error && <p className="mt-2 text-sm text-[var(--danger)]">{error}</p>}
      </Card>
      <Card className="overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[var(--border)] text-[var(--muted)]">
            <tr>
              <th className="px-4 py-2 font-medium">Name</th>
              <th className="px-4 py-2 font-medium">Email</th>
              <th className="px-4 py-2 font-medium">Role</th>
              <th className="px-4 py-2 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {query.data?.map((member) => (
              <tr key={member.id} className="border-b border-[var(--border)] last:border-0">
                <td className="px-4 py-2">{member.display_name}</td>
                <td className="px-4 py-2">{member.email}</td>
                <td className="px-4 py-2">{member.role}</td>
                <td className="px-4 py-2">{member.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {query.isLoading && <p className="p-4 text-sm text-[var(--muted)]">Loading members…</p>}
      </Card>
    </div>
  );
}
