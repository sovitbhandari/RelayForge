import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type Document = {
  id: string;
  title: string;
  source: string;
  source_uri: string | null;
  content: string;
};

export function KnowledgePage() {
  const { organizationId } = useAuth();
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("SSO login");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [error, setError] = useState<string | null>(null);
  const documents = useQuery({
    queryKey: ["documents", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<Document[]>("/api/v1/documents"),
  });
  const search = useQuery({
    queryKey: ["document-search", organizationId, query],
    enabled: Boolean(organizationId && query.trim()),
    queryFn: () => apiFetch<{ items: Document[] }>(`/api/v1/documents/search?q=${encodeURIComponent(query)}`),
  });
  const create = useMutation({
    mutationFn: () =>
      apiFetch<Document>("/api/v1/documents", {
        method: "POST",
        body: JSON.stringify({ title, content, source: "northstar-docs" }),
      }),
    onSuccess: async () => {
      setTitle("");
      setContent("");
      setError(null);
      await queryClient.invalidateQueries({ queryKey: ["documents", organizationId] });
    },
    onError: (err) => setError(err instanceof RequestError ? err.message : "Unable to ingest document."),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Knowledge documents</h1>
        <p className="text-sm text-[var(--muted)]">Retrieval is tenant-scoped keyword search. Simulated Northstar documents are labeled in metadata.</p>
      </div>
      {documents.error && (
        <p className="text-sm text-[var(--danger)]">
          {documents.error instanceof RequestError && documents.error.status === 403
            ? "You do not have permission to read documents."
            : "Unable to load documents."}
        </p>
      )}
      <Card>
        <label className="mb-1 block text-sm">Search</label>
        <Input value={query} onChange={(event) => setQuery(event.target.value)} />
        {search.data?.items.length === 0 && <p className="mt-2 text-sm text-[var(--muted)]">No matching documents.</p>}
        <ul className="mt-3 space-y-2 text-sm">
          {search.data?.items.map((document) => (
            <li key={document.id}>
              <div className="font-medium">{document.title}</div>
              <div className="text-[var(--muted)]">{document.content.slice(0, 180)}</div>
            </li>
          ))}
        </ul>
      </Card>
      <Card>
        <h2 className="text-sm font-medium">Ingest document</h2>
        <div className="mt-3 space-y-3">
          <Input placeholder="Title" value={title} onChange={(event) => setTitle(event.target.value)} />
          <textarea
            className="w-full rounded-md border border-[var(--border)] bg-[var(--surface)] px-3 py-2 text-sm"
            placeholder="Content"
            value={content}
            onChange={(event) => setContent(event.target.value)}
          />
          <Button onClick={() => create.mutate()} disabled={create.isPending}>
            Save document
          </Button>
          {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
        </div>
      </Card>
      <Card>
        <h2 className="text-sm font-medium">Collection</h2>
        {documents.data?.length === 0 && <p className="mt-2 text-sm text-[var(--muted)]">No documents in this organization.</p>}
        <ul className="mt-2 space-y-2 text-sm">
          {documents.data?.map((document) => (
            <li key={document.id}>
              {document.title} · {document.source}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
