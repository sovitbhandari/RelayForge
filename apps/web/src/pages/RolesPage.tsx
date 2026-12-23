import { useQuery } from "@tanstack/react-query";
import { Card } from "../components/ui/card";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import type { Role } from "../lib/types";

export function RolesPage() {
  const { organizationId } = useAuth();
  const query = useQuery({
    queryKey: ["roles", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<Role[]>("/api/v1/roles"),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Roles and permissions</h1>
      {query.data?.map((role) => (
        <Card key={role.id}>
          <h2 className="font-medium">{role.name}</h2>
          <p className="text-sm text-[var(--muted)]">{role.description}</p>
          <p className="mt-2 text-xs text-[var(--muted)]">{role.permissions.join(", ")}</p>
        </Card>
      ))}
    </div>
  );
}
