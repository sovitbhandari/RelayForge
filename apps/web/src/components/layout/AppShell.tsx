import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  BookOpen,
  Building2,
  CheckSquare,
  GitBranch,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Moon,
  Plug,
  ScrollText,
  Shield,
  Sun,
  Ticket,
  Users,
  Workflow,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useAuth } from "../../lib/auth-context";
import { Button } from "../ui/button";

const nav = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/tickets", label: "Tickets", icon: Ticket },
  { to: "/workflows", label: "Workflows", icon: Workflow },
  { to: "/executions", label: "Executions", icon: GitBranch },
  { to: "/approvals", label: "Approvals", icon: CheckSquare },
  { to: "/knowledge", label: "Knowledge", icon: BookOpen },
  { to: "/integrations", label: "Integrations", icon: Plug },
  { to: "/admin/members", label: "Members", icon: Users },
  { to: "/admin/roles", label: "Roles", icon: Shield },
  { to: "/admin/api-keys", label: "API keys", icon: KeyRound },
  { to: "/admin/audit", label: "Audit", icon: ScrollText },
  { to: "/settings", label: "Settings", icon: Building2 },
];

export function AppShell() {
  const { user, organizations, organizationId, switchOrganization, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const current = organizations.find((org) => org.id === organizationId);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  return (
    <div className="flex min-h-screen">
      <aside
        className={`border-r border-[var(--border)] bg-[var(--surface)] ${collapsed ? "w-16" : "w-60"} flex flex-col`}
      >
        <div className="flex items-center justify-between px-3 py-4">
          {!collapsed && <div className="text-sm font-semibold tracking-wide">RelayForge</div>}
          <Button variant="ghost" onClick={() => setCollapsed((value) => !value)} aria-label="Toggle sidebar">
            {collapsed ? "»" : "«"}
          </Button>
        </div>
        <nav className="flex flex-1 flex-col gap-1 px-2">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-md px-2 py-2 text-sm ${
                  isActive ? "bg-[var(--surface-2)] font-medium" : "text-[var(--muted)] hover:bg-[var(--surface-2)]"
                }`
              }
            >
              <item.icon size={16} />
              {!collapsed && item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface)] px-4 py-3">
          <div className="flex items-center gap-3">
            <label className="text-xs uppercase tracking-wide text-[var(--muted)]">Organization</label>
            <select
              aria-label="Organization"
              data-testid="organization-switcher"
              className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-sm"
              value={organizationId ?? ""}
              onChange={(event) => switchOrganization(event.target.value)}
            >
              {organizations.map((org) => (
                <option key={org.id} value={org.id}>
                  {org.name}
                </option>
              ))}
            </select>
            <span className="rounded border border-[var(--border)] px-2 py-0.5 text-xs text-[var(--muted)]">
              Local synthetic environment
            </span>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="ghost" onClick={() => setDark((value) => !value)} aria-label="Toggle theme">
              {dark ? <Sun size={16} /> : <Moon size={16} />}
            </Button>
            <div className="text-sm">
              <div>{user?.display_name}</div>
              <div className="text-xs text-[var(--muted)]">{current?.role ?? "No organization"}</div>
            </div>
            <Button
              variant="outline"
              onClick={async () => {
                await logout();
                navigate("/login");
              }}
            >
              <LogOut size={14} />
              Sign out
            </Button>
          </div>
        </header>
        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
