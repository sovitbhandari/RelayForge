import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button } from "../components/ui/button";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { RequestError } from "../lib/api";
import { useAuth } from "../lib/auth-context";

const schema = z.object({
  displayName: z.string().min(1),
  email: z.string().email(),
  password: z.string().min(12),
});

type FormValues = z.infer<typeof schema>;

export function RegisterPage() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { displayName: "", email: "", password: "" },
  });

  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <Card className="w-full max-w-md">
        <h1 className="text-xl font-semibold">Create an account</h1>
        <form
          className="mt-6 space-y-4"
          onSubmit={form.handleSubmit(async (values) => {
            setError(null);
            try {
              await registerUser(values.email, values.password, values.displayName);
              navigate("/");
            } catch (err) {
              setError(err instanceof RequestError ? err.message : "Unable to register.");
            }
          })}
        >
          <div>
            <label className="mb-1 block text-sm">Display name</label>
            <Input {...form.register("displayName")} />
          </div>
          <div>
            <label className="mb-1 block text-sm">Email</label>
            <Input type="email" {...form.register("email")} />
          </div>
          <div>
            <label className="mb-1 block text-sm">Password</label>
            <Input type="password" {...form.register("password")} />
          </div>
          {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
          <Button type="submit" className="w-full" disabled={form.formState.isSubmitting}>
            Create account
          </Button>
        </form>
        <p className="mt-4 text-sm text-[var(--muted)]">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </Card>
    </div>
  );
}
