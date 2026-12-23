import { useQuery } from "@tanstack/react-query";
import { Card } from "../components/ui/card";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type IntegrationList = {
  items: Array<{
    id: string;
    name: string;
    kind: string;
    status: string;
    base_url: string;
    capabilities: string[];
    label: string;
  }>;
};

export function IntegrationsPage() {
  const { organizationId } = useAuth();
  const query = useQuery({
    queryKey: ["integrations", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<IntegrationList>("/api/v1/integrations"),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Integration status</h1>
      {query.isLoading && <p className="text-sm text-[var(--muted)]">Loading integrations…</p>}
      {query.error && (
        <p className="text-sm text-[var(--danger)]">
          {query.error instanceof RequestError && query.error.status === 403
            ? "You do not have permission to view integrations."
            : "Unable to load integration status."}
        </p>
      )}
      {query.data?.items.map((integration) => (
        <Card key={integration.id}>
          <h2 className="text-sm font-medium">{integration.name}</h2>
          <p className="text-sm text-[var(--muted)]">{integration.label}</p>
          <p className="mt-2 text-sm">
            Kind {integration.kind}. Status {integration.status}. Endpoint {integration.base_url}.
          </p>
          <p className="mt-2 text-sm text-[var(--muted)]">Capabilities: {integration.capabilities.join(", ")}</p>
        </Card>
      ))}
    </div>
  );
}
