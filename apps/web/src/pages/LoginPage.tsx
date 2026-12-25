import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";
import { useState } from "react";

const schema = z.object({
  email: z.string().email(),
  password: z.string().min(1),
});

type FormValues = z.infer<typeof schema>;

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const form = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <Card className="w-full max-w-md">
        <h1 className="text-xl font-semibold">Sign in to RelayForge</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">
          Local demo credentials are synthetic and documented in the README.
        </p>
        <form
          className="mt-6 space-y-4"
          onSubmit={form.handleSubmit(async (values) => {
            setError(null);
            try {
              await login(values.email, values.password);
              navigate("/");
            } catch (err) {
              setError(err instanceof RequestError ? err.message : "Unable to sign in.");
            }
          })}
        >
          <div>
            <label className="mb-1 block text-sm" htmlFor="login-email">
              Email
            </label>
            <Input id="login-email" data-testid="login-email" type="email" autoComplete="username" {...form.register("email")} />
          </div>
          <div>
            <label className="mb-1 block text-sm" htmlFor="login-password">
              Password
            </label>
            <Input
              id="login-password"
              data-testid="login-password"
              type="password"
              autoComplete="current-password"
              {...form.register("password")}
            />
          </div>
          {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
          <Button type="submit" className="w-full" data-testid="login-submit" disabled={form.formState.isSubmitting}>
            Sign in
          </Button>
        </form>
        <p className="mt-4 text-sm text-[var(--muted)]">
          Need an account? <Link to="/register">Register</Link>
        </p>
      </Card>
    </div>
  );
}
