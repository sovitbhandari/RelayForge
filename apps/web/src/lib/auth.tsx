import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  apiFetch,
  clearSession,
  getOrganizationId,
  loginRequest,
  logoutRequest,
  restoreSession,
  setOrganizationId,
} from "./api";
import { AuthContext, type AuthState } from "./auth-context";
import type { Organization, User } from "./types";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [organizationId, setOrgId] = useState<string | null>(getOrganizationId());
  const [loading, setLoading] = useState(true);

  async function loadIdentity() {
    const restored = await restoreSession();
    if (!restored) {
      setUser(null);
      setOrganizations([]);
      return;
    }
    const me = await apiFetch<User>("/api/v1/auth/me");
    const orgs = await apiFetch<Organization[]>("/api/v1/organizations");
    setUser(me);
    setOrganizations(orgs);
    const selected = getOrganizationId();
    if (selected && orgs.some((org) => org.id === selected)) {
      setOrgId(selected);
    } else if (orgs[0]) {
      setOrganizationId(orgs[0].id);
      setOrgId(orgs[0].id);
    } else {
      setOrganizationId(null);
      setOrgId(null);
    }
  }

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        await Promise.resolve();
        if (!cancelled) {
          await loadIdentity();
        }
      } catch {
        if (!cancelled) {
          clearSession();
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const value = useMemo<AuthState>(
    () => ({
      user,
      organizations,
      organizationId,
      loading,
      async login(email, password) {
        await loginRequest(email, password);
        await loadIdentity();
      },
      async register(email, password, displayName) {
        await apiFetch<User>("/api/v1/auth/register", {
          method: "POST",
          body: JSON.stringify({ email, password, display_name: displayName }),
        });
        await loginRequest(email, password);
        await loadIdentity();
      },
      async logout() {
        await logoutRequest();
        setUser(null);
        setOrganizations([]);
        setOrgId(null);
      },
      async refreshOrganizations() {
        const orgs = await apiFetch<Organization[]>("/api/v1/organizations");
        setOrganizations(orgs);
        return orgs;
      },
      switchOrganization(nextId) {
        setOrganizationId(nextId);
        setOrgId(nextId);
      },
    }),
    [user, organizations, organizationId, loading],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
