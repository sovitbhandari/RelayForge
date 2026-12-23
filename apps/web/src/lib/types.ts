export type User = {
  id: string;
  email: string;
  display_name: string;
  status: string;
  created_at: string;
};

export type TokenResponse = {
  access_token: string;
  refresh_token: string | null;
  token_type: string;
  expires_in: number;
};

export type Organization = {
  id: string;
  name: string;
  slug: string;
  status: string;
  created_at: string;
  role: string | null;
};

export type Membership = {
  id: string;
  organization_id: string;
  user_id: string;
  email: string;
  display_name: string;
  role: string;
  status: string;
  created_at: string;
};

export type Role = {
  id: string;
  name: string;
  description: string;
  permissions: string[];
};

export type ApiKey = {
  id: string;
  organization_id: string;
  name: string;
  key_prefix: string;
  scopes: string[];
  role: string;
  expires_at: string | null;
  last_used_at: string | null;
  revoked_at: string | null;
  created_at: string;
  secret: string | null;
};

export type AuditRecord = {
  id: string;
  organization_id: string | null;
  actor_user_id: string | null;
  actor_type: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  outcome: string;
  correlation_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
};

export type Overview = {
  organization_id: string;
  member_count: number;
  active_api_key_count: number;
  audit_record_count: number;
  workflow_executions: number | null;
  pending_approvals: number | null;
  integration_health: string | null;
  ai_usage: number | null;
  notes: string[];
};

export type ApiError = {
  error: {
    code: string;
    message: string;
    request_id: string;
  };
};
