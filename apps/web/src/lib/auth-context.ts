import { createContext, useContext } from "react";
import type { Organization, User } from "./types";

export type AuthState = {
  user: User | null;
  organizations: Organization[];
  organizationId: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, displayName: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshOrganizations: () => Promise<Organization[]>;
  switchOrganization: (organizationId: string) => void;
};

export const AuthContext = createContext<AuthState | null>(null);

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
