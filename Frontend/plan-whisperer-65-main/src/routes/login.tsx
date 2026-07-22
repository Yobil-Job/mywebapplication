import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { toast } from "sonner";
import { HardHat, ArrowRight, Loader2 } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export const Route = createFileRoute("/login")({
  head: () => ({
    meta: [
      { title: "Sign in -- Sitesense" },
      { name: "description", content: "Sign in to your Sitesense project workspace." },
    ],
  }),
  component: LoginPage,
});

function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("owner@demo.com");
  const [password, setPassword] = useState("pass123");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      await login(email, password);
      toast.success("Welcome back");
      navigate({ to: "/" });
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid min-h-screen bg-blueprint lg:grid-cols-2">
      <aside className="relative hidden overflow-hidden lg:block">
        <div className="absolute inset-0 bg-gradient-to-br from-primary/25 via-transparent to-accent/20" />
        <div className="relative flex h-full flex-col justify-between p-12">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-[var(--shadow-glow)]">
              <HardHat className="h-5 w-5" strokeWidth={2.5} />
            </div>
            <div>
              <div className="font-display text-xl font-semibold">Sitesense</div>
              <div className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
                Construction Intelligence
              </div>
            </div>
          </Link>

          <div className="space-y-6">
            <h1 className="max-w-md font-display text-4xl font-semibold leading-tight">
              Turn contracts and site reports into <span className="text-gradient-primary">live project intelligence.</span>
            </h1>
            <p className="max-w-md text-sm leading-relaxed text-muted-foreground">
              Sitesense reads your baseline plan, compares it to weekly progress, and flags risk before it hits your critical path -- grounded in the actual numbers on your project.
            </p>
            <div className="grid max-w-md grid-cols-3 gap-2 pt-2">
              {[
                { label: "AI extraction", detail: "Contracts -> structured baseline" },
                { label: "Risk scoring", detail: "Grounded in variance" },
                { label: "Assistant", detail: "Data-cited answers" },
              ].map((f) => (
                <div key={f.label} className="glass-card p-3">
                  <div className="text-xs font-semibold">{f.label}</div>
                  <div className="mt-1 text-[10px] leading-tight text-muted-foreground">
                    {f.detail}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
            Powered by AI -- Live backend
          </div>
        </div>
      </aside>

      <section className="flex items-center justify-center p-6 lg:p-12">
        <div className="w-full max-w-md space-y-8">
          <div>
            <h2 className="font-display text-3xl font-semibold">Sign in</h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Welcome back. Access your project workspace.
            </p>
          </div>

          <form onSubmit={onSubmit} className="space-y-5">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              {loading ? (
                <><Loader2 className="mr-1 h-4 w-4 animate-spin" /> Signing in...</>
              ) : (
                <>Sign in <ArrowRight className="ml-1 h-4 w-4" /></>
              )}
            </Button>
          </form>

          <div className="rounded-lg border border-border bg-surface/60 p-4 text-xs">
            <div className="mb-1.5 font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
              Demo accounts
            </div>
            <div className="space-y-0.5 font-mono">
              <div><span className="text-primary">owner@demo.com</span> / pass123 -- project owner</div>
              <div><span className="text-primary">site@demo.com</span> / pass123 -- contributor</div>
            </div>
          </div>

          <p className="text-center text-sm text-muted-foreground">
            No account?{" "}
            <Link to="/register" className="font-medium text-primary hover:underline">
              Create one
            </Link>
          </p>
        </div>
      </section>
    </div>
  );
}
