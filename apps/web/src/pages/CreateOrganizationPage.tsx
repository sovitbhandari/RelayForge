import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { apiFetch, RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import type { Organization } from "../lib/types";

export function CreateOrganizationPage() {
  const { refreshOrganizations, switchOrganization } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  return (
    <div className="mx-auto max-w-lg">
      <Card>
        <h1 className="text-xl font-semibold">Create organization</h1>
        <form
          className="mt-4 space-y-4"
          onSubmit={async (event) => {
            event.preventDefault();
            setError(null);
            try {
              const organization = await apiFetch<Organization>("/api/v1/organizations", {
                method: "POST",
                body: JSON.stringify({ name }),
              });
              await refreshOrganizations();
              switchOrganization(organization.id);
              navigate("/");
            } catch (err) {
              setError(err instanceof RequestError ? err.message : "Unable to create organization.");
            }
          }}
        >
          <div>
            <label className="mb-1 block text-sm">Organization name</label>
            <Input value={name} onChange={(event) => setName(event.target.value)} />
          </div>
          {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
          <Button type="submit">Create</Button>
        </form>
      </Card>
    </div>
  );
}
