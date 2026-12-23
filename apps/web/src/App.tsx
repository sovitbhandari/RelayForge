import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Navigate, Route, BrowserRouter as Router, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { AuthProvider } from "./lib/auth";
import { useAuth } from "./lib/auth-context";
import { ApiKeysPage } from "./pages/ApiKeysPage";
import { ApprovalDetailPage } from "./pages/ApprovalDetailPage";
import { ApprovalsPage } from "./pages/ApprovalsPage";
import { AuditPage } from "./pages/AuditPage";
import { CreateOrganizationPage } from "./pages/CreateOrganizationPage";
import { ExecutionDetailPage } from "./pages/ExecutionDetailPage";
import { ExecutionsPage } from "./pages/ExecutionsPage";
import { IntegrationsPage } from "./pages/IntegrationsPage";
import { KnowledgePage } from "./pages/KnowledgePage";
import { LoginPage } from "./pages/LoginPage";
import { MembersPage } from "./pages/MembersPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RegisterPage } from "./pages/RegisterPage";
import { RolesPage } from "./pages/RolesPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TicketsPage } from "./pages/TicketsPage";
import { WorkflowsPage } from "./pages/WorkflowsPage";
import type { ReactNode } from "react";

const queryClient = new QueryClient();

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="p-6 text-sm text-[var(--muted)]">Loading session…</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

function AuthenticatedLayout() {
  const { organizations, loading } = useAuth();
  if (loading) {
    return <div className="p-6 text-sm text-[var(--muted)]">Loading session…</div>;
  }
  if (organizations.length === 0) {
    return <CreateOrganizationPage />;
  }
  return <AppShell />;
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <Router>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route
              element={
                <RequireAuth>
                  <AuthenticatedLayout />
                </RequireAuth>
              }
            >
              <Route path="/" element={<OverviewPage />} />
              <Route path="/tickets" element={<TicketsPage />} />
              <Route path="/workflows" element={<WorkflowsPage />} />
              <Route path="/executions" element={<ExecutionsPage />} />
              <Route path="/executions/:executionId" element={<ExecutionDetailPage />} />
              <Route path="/approvals" element={<ApprovalsPage />} />
              <Route path="/approvals/:approvalId" element={<ApprovalDetailPage />} />
              <Route path="/knowledge" element={<KnowledgePage />} />
              <Route path="/integrations" element={<IntegrationsPage />} />
              <Route path="/admin/members" element={<MembersPage />} />
              <Route path="/admin/roles" element={<RolesPage />} />
              <Route path="/admin/api-keys" element={<ApiKeysPage />} />
              <Route path="/admin/audit" element={<AuditPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/organizations/new" element={<CreateOrganizationPage />} />
            </Route>
          </Routes>
        </Router>
      </AuthProvider>
    </QueryClientProvider>
  );
}
