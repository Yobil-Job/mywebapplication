import { useState } from "react";
import { toast } from "sonner";
import { UserPlus, Mail, Loader2, Crown, Shield, Trash2 } from "lucide-react";
import { useMembers, useAddMember, useRemoveMember } from "@/lib/queries";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

export function MembersDialog({
  projectId,
  children,
}: {
  projectId: string;
  children: React.ReactNode;
}) {
  const { data: members = [], isLoading } = useMembers(projectId);
  const addMember = useAddMember(projectId);
  const removeMember = useRemoveMember(projectId);
  const [email, setEmail] = useState("");

  function add(e: React.FormEvent) {
    e.preventDefault();
    if (!email.trim()) return;
    addMember.mutate(
      { email: email.trim() },
      {
        onSuccess: () => {
          toast.success("Contributor added");
          setEmail("");
        },
        onError: (err) => toast.error(err.message || "Failed to add member"),
      },
    );
  }

  return (
    <Dialog>
      <DialogTrigger asChild>{children}</DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Project team</DialogTitle>
        </DialogHeader>

        <div className="space-y-2">
          {isLoading ? (
            [1, 2].map((i) => (
              <div key={i} className="flex items-center gap-3 rounded-md border border-border bg-surface p-3">
                <Skeleton className="h-9 w-9 rounded-full" />
                <div className="flex-1">
                  <Skeleton className="h-4 w-24" />
                  <Skeleton className="mt-1 h-3 w-32" />
                </div>
                <Skeleton className="h-5 w-16" />
              </div>
            ))
          ) : members.length === 0 ? (
            <div className="py-6 text-center text-sm text-muted-foreground">
              No members yet.
            </div>
          ) : (
            members.map((m) => (
              <div
                key={m.id}
                className="flex items-center justify-between rounded-md border border-border bg-surface p-3"
              >
                <div className="flex items-center gap-3">
                  <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/20 text-sm font-semibold text-primary">
                    {m.name.slice(0, 1).toUpperCase()}
                  </div>
                  <div>
                    <div className="text-sm font-medium">{m.name}</div>
                    <div className="text-xs text-muted-foreground">{m.email}</div>
                  </div>
                </div>
                <Badge variant="outline" className="gap-1 capitalize">
                  {m.role === "owner" ? <Crown className="h-3 w-3" /> : <Shield className="h-3 w-3" />}
                  {m.role}
                </Badge>
                {m.role !== "owner" && (
                  <button
                    onClick={() => {
                      if (confirm(`Remove ${m.name} from the project?`)) {
                        removeMember.mutate(m.id, {
                          onSuccess: () => toast.success(`${m.name} removed`),
                          onError: (err) => toast.error(err.message || "Failed to remove"),
                        });
                      }
                    }}
                    className="ml-2 rounded p-1 text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            ))
          )}
        </div>

        <form onSubmit={add} className="space-y-2 border-t border-border pt-4">
          <div className="text-xs font-mono uppercase tracking-widest text-muted-foreground">
            Add contributor
          </div>
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Mail className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                type="email"
                required
                placeholder="site@demo.com"
                className="pl-9"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <Button type="submit" disabled={addMember.isPending}>
              {addMember.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <><UserPlus className="h-4 w-4" /> Add</>
              )}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
