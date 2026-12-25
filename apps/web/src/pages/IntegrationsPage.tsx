import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { API_BASE, apiFetch, getAccessToken, getOrganizationId, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type Connector = {
  connector_type: string;
  display_name: string;
  description: string;
  capabilities: string[];
  auth_requirements: { types?: string[] };
  config_schema: { properties?: Record<string, { type?: string }> };
  simulated: boolean;
};

type Integration = {
  id: string;
  name: string;
  connector_type: string;
  status: string;
  enabled: boolean;
  simulated: boolean;
  verified_live: boolean;
  capabilities: string[];
  last_test_at: string | null;
  last_sync_at: string | null;
  last_error: string | null;
};

type SyncJob = {
  id: string;
  integration_id: string;
  status: string;
  records_read: number;
  records_written: number;
  records_failed: number;
  error_detail: string | null;
};

type Preview = {
  row_count?: number;
  preview?: unknown[];
  errors?: unknown[];
  unexpected_columns?: string[];
  headers?: string[];
};

type Health = {
  last_successful_connection_test: string | null;
  last_successful_synchronization: string | null;
  synchronization_failures: number;
  authentication_status: string;
  rate_limited: boolean;
  capabilities: string[];
};

export function IntegrationsPage() {
  const { organizationId } = useAuth();
  const queryClient = useQueryClient();
  const [name, setName] = useState("Fixture REST");
  const [connectorType, setConnectorType] = useState("rest");
  const [baseUrl, setBaseUrl] = useState("http://simulations:8090/rest");
  const [token, setToken] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [resources, setResources] = useState<Array<Record<string, unknown>>>([]);
  const [mappingText, setMappingText] = useState(
    JSON.stringify(
      {
        source_id_field: "id",
        required: ["ticket_id"],
        fields: { id: "ticket_id", subject: "subject" },
      },
      null,
      2,
    ),
  );

  const catalog = useQuery({
    queryKey: ["connectors", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<{ items: Connector[] }>("/api/v1/connectors"),
  });
  const integrations = useQuery({
    queryKey: ["integrations", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<{ items: Integration[] }>("/api/v1/integrations"),
  });
  const jobs = useQuery({
    queryKey: ["sync-jobs", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<{ items: SyncJob[] }>("/api/v1/sync-jobs"),
    refetchInterval: 2000,
  });
  const metrics = useQuery({
    queryKey: ["integration-metrics", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () =>
      apiFetch<{ items: Array<{ operation: string; outcome: string; count: number; avg_latency_ms: number }> }>(
        "/api/v1/integrations/metrics",
      ),
  });

  const selected = useMemo(
    () => integrations.data?.items.find((item) => item.id === selectedId) ?? integrations.data?.items[0],
    [integrations.data, selectedId],
  );
  const health = useQuery({
    queryKey: ["integration-health", organizationId, selected?.id],
    enabled: Boolean(organizationId && selected?.id),
    queryFn: () => apiFetch<Health>(`/api/v1/integrations/${selected?.id}/health`),
  });
  const records = useQuery({
    queryKey: ["integration-records", organizationId, selected?.id],
    enabled: Boolean(organizationId && selected?.id),
    queryFn: () => apiFetch<{ count: number }>(`/api/v1/integrations/${selected?.id}/records`),
  });

  const selectedConnector = catalog.data?.items.find((item) => item.connector_type === connectorType);

  const create = useMutation({
    mutationFn: async () => {
      let credentialId: string | null = null;
      if (token) {
        const credential = await apiFetch<{ id: string }>("/api/v1/credentials", {
          method: "POST",
          body: JSON.stringify({
            name: `${name} credential`,
            auth_type: connectorType === "postgresql" ? "password" : "bearer",
            payload: connectorType === "postgresql" ? { username: "customer_reader", password: token } : { token },
          }),
        });
        credentialId = credential.id;
        setToken("");
      }
      const config =
        connectorType === "rest"
          ? {
              base_url: baseUrl,
              health_path: "/health",
              read_path: "/items",
              records_field: "items",
              pagination: { style: "page", page_param: "page" },
            }
          : connectorType === "github"
            ? { api_base_url: baseUrl || "http://simulations:8090/github", owner: "northstar", repo: "support" }
            : connectorType === "slack"
              ? { api_base_url: baseUrl || "http://simulations:8090/slack/api", allowed_channel_ids: ["C-SUPPORT"] }
              : connectorType === "postgresql"
                ? {
                    host: "localhost",
                    port: 5433,
                    database: "customer_ops",
                    queries: {
                      list_records:
                        "SELECT shipment_id AS id, shipment_id, tracking_number, status, delay_hours, updated_at AS cursor FROM shipments WHERE (%(cursor)s IS NULL OR updated_at > %(cursor)s::timestamptz) ORDER BY updated_at, shipment_id LIMIT %(limit)s",
                    },
                  }
                : connectorType === "csv"
                  ? { id_column: "id" }
                  : { base_url: "http://simulations:8090" };
      return apiFetch<Integration>("/api/v1/integrations", {
        method: "POST",
        body: JSON.stringify({ name, connector_type: connectorType, config, credential_id: credentialId }),
      });
    },
    onSuccess: (created) => {
      setSelectedId(created.id);
      setMessage(`Created ${created.name}. Status ${created.status}.`);
      void queryClient.invalidateQueries({ queryKey: ["integrations"] });
    },
    onError: (error) => {
      setMessage(error instanceof RequestError ? error.message : "Unable to create integration.");
    },
  });

  const test = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/integrations/${id}/test`, { method: "POST" }),
    onSuccess: () => {
      setMessage("Connection test completed.");
      void queryClient.invalidateQueries({ queryKey: ["integrations"] });
      void queryClient.invalidateQueries({ queryKey: ["integration-health"] });
    },
    onError: (error) => setMessage(error instanceof RequestError ? error.message : "Connection test failed."),
  });

  const enable = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/integrations/${id}/enable`, { method: "POST" }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["integrations"] }),
    onError: (error) => setMessage(error instanceof RequestError ? error.message : "Unable to enable integration."),
  });

  const disable = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/integrations/${id}/disable`, { method: "POST" }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["integrations"] }),
  });

  const discover = useMutation({
    mutationFn: (id: string) => apiFetch<{ items: Array<Record<string, unknown>> }>(`/api/v1/integrations/${id}/discover`, { method: "POST" }),
    onSuccess: (result) => {
      setResources(result.items);
      setMessage(`Discovered ${result.items.length} resources.`);
    },
    onError: (error) => setMessage(error instanceof RequestError ? error.message : "Resource discovery failed."),
  });

  const saveMapping = useMutation({
    mutationFn: async () => {
      if (!selected) throw new Error("Select an integration first.");
      return apiFetch(`/api/v1/integrations/${selected.id}/mappings`, {
        method: "POST",
        body: JSON.stringify({ domain: selected.connector_type === "csv" ? "csv" : "support_ticket", mapping: JSON.parse(mappingText) }),
      });
    },
    onSuccess: () => setMessage("Field mapping saved."),
    onError: (error) => setMessage(error instanceof RequestError ? error.message : "Unable to save mapping."),
  });

  const loadPreview = useMutation({
    mutationFn: async () => {
      if (!selected) throw new Error("Select an integration first.");
      return apiFetch<Preview>(`/api/v1/integrations/${selected.id}/preview`);
    },
    onSuccess: (result) => {
      setPreview(result);
      setMessage("Import preview loaded.");
    },
    onError: (error) => setMessage(error instanceof RequestError ? error.message : "Unable to load preview."),
  });

  const sync = useMutation({
    mutationFn: (integration: Integration) =>
      apiFetch(`/api/v1/integrations/${integration.id}/sync`, {
        method: "POST",
        body: JSON.stringify({
          mode: "incremental",
          resource:
            integration.connector_type === "northstar_support"
              ? "tickets"
              : integration.connector_type === "github"
                ? "issues"
                : integration.connector_type === "postgresql"
                  ? "list_records"
                  : integration.connector_type === "csv"
                    ? "rows"
                    : "/items",
        }),
      }),
    onSuccess: () => {
      setMessage("Synchronization job queued.");
      void queryClient.invalidateQueries({ queryKey: ["sync-jobs"] });
    },
    onError: (error) => setMessage(error instanceof RequestError ? error.message : "Unable to start synchronization."),
  });

  async function uploadCsv(file: File) {
    if (!selected) return;
    const body = new FormData();
    body.append("file", file);
    const headers = new Headers();
    const access = getAccessToken();
    if (access) headers.set("Authorization", `Bearer ${access}`);
    const org = getOrganizationId();
    if (org) headers.set("X-Organization-Id", org);
    const response = await fetch(`${API_BASE}/api/v1/integrations/${selected.id}/csv`, {
      method: "POST",
      headers,
      credentials: "include",
      body,
    });
    if (!response.ok) {
      setMessage("CSV upload failed.");
      return;
    }
    const result = (await response.json()) as Preview;
    setPreview(result);
    setMessage(`CSV preview loaded ${result.row_count ?? 0} rows with ${(result.errors ?? []).length} reported issues.`);
  }

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Integrations</h1>
      <p className="text-sm text-[var(--muted)]">
        Connector status comes from the API. Simulated connections are labeled and are not live provider verifications.
      </p>
      {message && (
        <p className="text-sm" data-testid="integration-message">
          {message}
        </p>
      )}
      {catalog.isLoading && <p className="text-sm text-[var(--muted)]">Loading connector catalog…</p>}
      {catalog.error && (
        <p className="text-sm text-[var(--danger)]">
          {catalog.error instanceof RequestError && catalog.error.status === 403
            ? "You do not have permission to view integrations."
            : "Unable to load the connector catalog."}
        </p>
      )}
      <div className="grid gap-3 md:grid-cols-2" data-testid="connector-catalog">
        {catalog.data?.items.map((connector) => (
          <Card key={connector.connector_type}>
            <h2 className="text-sm font-medium">{connector.display_name}</h2>
            <p className="text-sm text-[var(--muted)]">{connector.description}</p>
            <p className="mt-2 text-xs text-[var(--muted)]">Capabilities: {connector.capabilities.join(", ")}</p>
            <p className="text-xs text-[var(--muted)]">Auth: {(connector.auth_requirements.types ?? []).join(", ")}</p>
          </Card>
        ))}
      </div>

      <Card>
        <h2 className="text-sm font-medium">Create integration</h2>
        <p className="mt-1 text-xs text-[var(--muted)]">
          Configuration fields follow the selected connector schema
          {selectedConnector ? `: ${Object.keys(selectedConnector.config_schema.properties ?? {}).join(", ")}` : "."}
        </p>
        <div className="mt-3 grid gap-2 md:grid-cols-2">
          <Input
            aria-label="Integration name"
            data-testid="integration-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
          <select
            aria-label="Connector type"
            data-testid="connector-type"
            className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2 py-2 text-sm"
            value={connectorType}
            onChange={(event) => setConnectorType(event.target.value)}
          >
            {(catalog.data?.items ?? []).map((connector) => (
              <option key={connector.connector_type} value={connector.connector_type}>
                {connector.display_name}
              </option>
            ))}
          </select>
          <Input
            aria-label="Base URL"
            data-testid="integration-base-url"
            value={baseUrl}
            onChange={(event) => setBaseUrl(event.target.value)}
          />
          <Input
            aria-label="Credential secret"
            data-testid="credential-secret"
            type="password"
            placeholder="Token or password"
            value={token}
            onChange={(event) => setToken(event.target.value)}
          />
        </div>
        <Button className="mt-3" data-testid="create-integration" onClick={() => create.mutate()} disabled={create.isPending}>
          Create integration
        </Button>
      </Card>

      <Card>
        <h2 className="text-sm font-medium">Configured integrations</h2>
        {integrations.isLoading && <p className="text-sm text-[var(--muted)]">Loading integrations…</p>}
        {integrations.data?.items.length === 0 && <p className="text-sm text-[var(--muted)]">No integrations configured.</p>}
        <div className="mt-3 space-y-3">
          {integrations.data?.items.map((integration) => (
            <div key={integration.id} className="rounded-md border border-[var(--border)] p-3" data-testid="integration-row">
              <button className="text-left text-sm font-medium" onClick={() => setSelectedId(integration.id)}>
                {integration.name}
              </button>
              <p className="text-sm text-[var(--muted)]" data-testid="integration-status">
                {integration.connector_type}. Status {integration.status}. Enabled {String(integration.enabled)}.
                {integration.simulated ? " Simulated." : ""}
                {integration.verified_live ? " Live connection verified." : " Live connection not verified."}
              </p>
              <p className="text-xs text-[var(--muted)]">
                Last test {integration.last_test_at ?? "never"}. Last sync {integration.last_sync_at ?? "never"}.
              </p>
              {integration.last_error && <p className="text-xs text-[var(--danger)]">{integration.last_error}</p>}
              <div className="mt-2 flex flex-wrap gap-2">
                <Button variant="outline" data-testid="test-connection" onClick={() => test.mutate(integration.id)}>
                  Test connection
                </Button>
                <Button variant="outline" onClick={() => discover.mutate(integration.id)}>
                  Discover resources
                </Button>
                <Button variant="outline" data-testid="enable-integration" onClick={() => enable.mutate(integration.id)}>
                  Enable
                </Button>
                <Button variant="outline" onClick={() => disable.mutate(integration.id)}>
                  Disable
                </Button>
                <Button variant="outline" data-testid="sync-integration" onClick={() => sync.mutate(integration)}>
                  Synchronize
                </Button>
              </div>
            </div>
          ))}
        </div>
      </Card>

      {selected && (
        <Card>
          <h2 className="text-sm font-medium">Data source details</h2>
          <p className="mt-2 text-sm text-[var(--muted)]">
            Selected {selected.name}. Normalized records: {records.data?.count ?? 0}.
          </p>
          {health.data && (
            <ul className="mt-2 space-y-1 text-sm" data-testid="integration-health">
              <li>Last successful connection test: {health.data.last_successful_connection_test ?? "never"}</li>
              <li>Last successful synchronization: {health.data.last_successful_synchronization ?? "never"}</li>
              <li>Synchronization failures: {health.data.synchronization_failures}</li>
              <li>Authentication status: {health.data.authentication_status}</li>
              <li>Rate limited: {String(health.data.rate_limited)}</li>
              <li>Capabilities: {health.data.capabilities.join(", ")}</li>
            </ul>
          )}
          <div className="mt-3 flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => loadPreview.mutate()}>
              Preview records
            </Button>
            <Button variant="outline" onClick={() => saveMapping.mutate()}>
              Save field mapping
            </Button>
          </div>
          <textarea
            aria-label="Field mapping"
            className="mt-3 h-32 w-full rounded-md border border-[var(--border)] bg-[var(--surface)] p-2 text-xs"
            value={mappingText}
            onChange={(event) => setMappingText(event.target.value)}
          />
          {resources.length > 0 && (
            <pre className="mt-3 overflow-x-auto rounded bg-[var(--surface-2)] p-2 text-xs">{JSON.stringify(resources, null, 2)}</pre>
          )}
          {preview && (
            <pre className="mt-3 overflow-x-auto rounded bg-[var(--surface-2)] p-2 text-xs" data-testid="import-preview">
              {JSON.stringify(preview, null, 2)}
            </pre>
          )}
        </Card>
      )}

      {selected?.connector_type === "csv" && (
        <Card>
          <h2 className="text-sm font-medium">CSV import</h2>
          <input
            aria-label="CSV file"
            data-testid="csv-file"
            className="mt-2 block text-sm"
            type="file"
            accept=".csv,text/csv"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void uploadCsv(file);
            }}
          />
        </Card>
      )}

      <Card>
        <h2 className="text-sm font-medium">Synchronization jobs</h2>
        {jobs.data?.items.length === 0 && <p className="text-sm text-[var(--muted)]">No synchronization jobs yet.</p>}
        {jobs.data?.items.map((job) => (
          <p key={job.id} className="text-sm" data-testid="sync-job">
            {job.status}: read {job.records_read}, wrote {job.records_written}, failed {job.records_failed}
            {job.error_detail ? ` — ${job.error_detail}` : ""}
          </p>
        ))}
      </Card>

      <Card>
        <h2 className="text-sm font-medium">Connector metrics</h2>
        {metrics.data?.items.length === 0 && <p className="text-sm text-[var(--muted)]">No connector metrics recorded yet.</p>}
        {metrics.data?.items.map((item) => (
          <p key={`${item.operation}-${item.outcome}`} className="text-sm">
            {item.operation} {item.outcome}: {item.count} calls, average {item.avg_latency_ms.toFixed(1)} ms
          </p>
        ))}
      </Card>
    </div>
  );
}
