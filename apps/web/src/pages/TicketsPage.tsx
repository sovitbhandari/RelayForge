import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

type TicketList = {
  simulated: boolean;
  label: string;
  items: Array<{ id: string; subject: string; status: string; priority: string; customer_id: string }>;
};

type EventRecord = {
  id: string;
  source_event_id: string;
  processing_status: string;
  duplicate: boolean;
  payload: { ticket_id?: string };
};

export function TicketsPage() {
  const { organizationId } = useAuth();
  const queryClient = useQueryClient();
  const [ticketId, setTicketId] = useState("NS-1001");
  const [sourceEventId, setSourceEventId] = useState("evt-ns-1001");
  const [message, setMessage] = useState<string | null>(null);
  const tickets = useQuery({
    queryKey: ["tickets", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<TicketList>("/api/v1/support/tickets"),
  });
  const events = useQuery({
    queryKey: ["events", organizationId],
    enabled: Boolean(organizationId),
    queryFn: () => apiFetch<EventRecord[]>("/api/v1/events"),
  });
  const submit = useMutation({
    mutationFn: () =>
      apiFetch<EventRecord>("/api/v1/events", {
        method: "POST",
        body: JSON.stringify({
          source: "northstar-support",
          source_event_id: sourceEventId,
          event_type: "support.ticket.created",
          ticket_id: ticketId,
        }),
      }),
    onSuccess: async (event) => {
      setMessage(event.duplicate ? "Duplicate event accepted without starting a second workflow." : "Event persisted and queued.");
      await queryClient.invalidateQueries({ queryKey: ["events", organizationId] });
      await queryClient.invalidateQueries({ queryKey: ["executions", organizationId] });
    },
    onError: (err) => setMessage(err instanceof RequestError ? err.message : "Unable to submit event."),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Northstar support tickets</h1>
        <p className="text-sm text-[var(--muted)]">
          Ticket data comes from the simulated Northstar support API. It is not a live customer system.
        </p>
      </div>
      {tickets.isLoading && <p className="text-sm text-[var(--muted)]">Loading tickets…</p>}
      {tickets.error && (
        <p className="text-sm text-[var(--danger)]">
          {tickets.error instanceof RequestError && tickets.error.status === 403
            ? "You do not have permission to view integrations."
            : "Unable to load simulated tickets."}
        </p>
      )}
      {tickets.data && tickets.data.items.length === 0 && (
        <Card>
          <p className="text-sm text-[var(--muted)]">No simulated tickets are configured for this organization.</p>
        </Card>
      )}
      {tickets.data && tickets.data.items.length > 0 && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--border)] text-[var(--muted)]">
              <tr>
                <th className="px-4 py-2 font-medium">Ticket</th>
                <th className="px-4 py-2 font-medium">Subject</th>
                <th className="px-4 py-2 font-medium">Priority</th>
                <th className="px-4 py-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {tickets.data.items.map((ticket) => (
                <tr key={ticket.id} className="border-b border-[var(--border)] last:border-0">
                  <td className="px-4 py-2">{ticket.id}</td>
                  <td className="px-4 py-2">{ticket.subject}</td>
                  <td className="px-4 py-2">{ticket.priority}</td>
                  <td className="px-4 py-2">{ticket.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      <Card>
        <h2 className="text-sm font-medium">Submit support ticket event</h2>
        <form
          className="mt-3 flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            submit.mutate();
          }}
        >
          <div>
            <label className="mb-1 block text-sm" htmlFor="ticket-id">
              Ticket ID
            </label>
            <Input id="ticket-id" data-testid="ticket-id" value={ticketId} onChange={(event) => setTicketId(event.target.value)} />
          </div>
          <div>
            <label className="mb-1 block text-sm" htmlFor="source-event-id">
              Source event ID
            </label>
            <Input
              id="source-event-id"
              data-testid="source-event-id"
              value={sourceEventId}
              onChange={(event) => setSourceEventId(event.target.value)}
            />
          </div>
          <Button type="submit" data-testid="submit-ticket-event" disabled={submit.isPending}>
            Start investigation
          </Button>
        </form>
        {message && <p className="mt-2 text-sm">{message}</p>}
        <p className="mt-2 text-sm text-[var(--muted)]">
          After submission, open <Link to="/executions">executions</Link> to follow the workflow.
        </p>
      </Card>
      <Card>
        <h2 className="text-sm font-medium">Recent events</h2>
        {events.data?.length === 0 && <p className="mt-2 text-sm text-[var(--muted)]">No events ingested yet.</p>}
        <ul className="mt-2 space-y-2 text-sm">
          {events.data?.map((event) => (
            <li key={event.id}>
              {event.source_event_id} · {event.payload.ticket_id} · {event.processing_status}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
