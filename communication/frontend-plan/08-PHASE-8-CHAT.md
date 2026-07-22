# Phase 8 — Team Chat

> Project-level team messaging with role badges, auto-scroll, real-time feel.

## Overview

This phase rewrites 1 file. Chat messages are stored server-side and fetched via API. Messages are linked to both a project and optionally a report — this is how the AI can reference recent reports when answering questions. The chat is poll-based (not WebSocket) for simplicity.

## Steps

### Step 8.1 — Rewrite `src/features/project/ChatTab.tsx`

Replace mock data with React Query hooks.

**Changes:**

#### Imports
```tsx
import { useState, useRef, useEffect } from "react";
import { Send, MessageCircle } from "lucide-react";
import { useChatMessages, useSendMessage } from "@/lib/queries";
import { useAuth } from "@/lib/auth-context";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
```

#### ChatTab Component
```tsx
export function ChatTab({ projectId }: { projectId: string }) {
  const { data: messages = [], isLoading } = useChatMessages(projectId);
  const sendMessage = useSendMessage(projectId);
  const { user } = useAuth();
  const [text, setText] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function send(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || !user) return;
    sendMessage.mutate(
      { sender_name: user.email.split("@")[0], content: trimmed },
      {
        onSuccess: () => setText(""),
        onError: (err) => console.error("Chat send failed:", err),
      }
    );
  }

  return (
    <div className="glass-card flex h-[60vh] flex-col">
      <div className="flex items-center gap-2 border-b border-border px-5 py-3">
        <MessageCircle className="h-4 w-4 text-primary" />
        <h2 className="font-display text-lg font-semibold">Team chat</h2>
        <Badge variant="outline" className="ml-auto font-mono text-[10px]">
          {messages.length} message{messages.length !== 1 ? "s" : ""}
        </Badge>
      </div>

      <div className="flex-1 overflow-y-auto px-5 py-4">
        {isLoading ? (
          <ChatSkeleton />
        ) : messages.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
            Start the conversation — ask a question about project status or report progress.
          </div>
        ) : (
          <div className="space-y-4">
            {messages.map((m) => (
              <ChatMessage key={m.id} message={m} isOwn={m.sender_name === user?.email.split("@")[0]} />
            ))}
            <div ref={endRef} />
          </div>
        )}
      </div>

      <form onSubmit={send} className="flex items-end gap-3 border-t border-border p-4">
        <Textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type a message…"
          rows={1}
          className="min-h-[42px] resize-none"
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send(e);
            }
          }}
        />
        <Button type="submit" size="icon" disabled={!text.trim() || sendMessage.isPending}>
          <Send className="h-4 w-4" />
        </Button>
      </form>
    </div>
  );
}
```

#### ChatMessage Component
```tsx
function ChatMessage({
  message,
  isOwn,
}: {
  message: { id: string; sender_name: string; content: string; sender_type: string; created_at: string };
  isOwn: boolean;
}) {
  const roleBadge =
    message.sender_type === "system"
      ? <Badge className="border border-success/40 bg-success/10 text-success text-[10px]">system</Badge>
      : message.sender_type === "ai"
        ? <Badge className="border border-info/40 bg-info/10 text-info text-[10px]">AI</Badge>
        : null;

  return (
    <div className={`flex flex-col ${isOwn ? "items-end" : "items-start"}`}>
      <div className="flex items-center gap-2">
        <span className="text-xs font-medium text-muted-foreground">{message.sender_name}</span>
        {roleBadge}
        <span className="text-[10px] text-muted-foreground">
          {new Date(message.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </span>
      </div>
      <div className={`mt-1 max-w-[80%] rounded-lg px-4 py-2 text-sm leading-relaxed ${
        isOwn
          ? "bg-primary/90 text-primary-foreground"
          : "bg-surface border border-border"
      }`}>
        {message.content}
      </div>
    </div>
  );
}

function ChatSkeleton() {
  return (
    <div className="space-y-3 animate-pulse">
      {[1, 2, 3].map((i) => (
        <div key={i} className="flex flex-col items-start gap-1">
          <div className="h-3 w-16 rounded bg-muted/30" />
          <div className="h-10 w-48 rounded-lg bg-muted/20" />
        </div>
      ))}
    </div>
  );
}
```

---

## Chat + AI Integration

Chat messages are stored in `messages` table with `sender_type`:
- `user` — human contributor
- `ai` — response from AI assistant (Phase 9)
- `system` — system notifications (report submitted, risk flagged, etc.)

When the AI assistant answers a question (Phase 9), it creates a `messages` entry with `sender_type=ai`, so it appears in the chat thread alongside human messages.

---

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] Chat tab shows message count in header badge
- [ ] Empty state: "Start the conversation" message
- [ ] Type message → press Enter or click Send → message appears
- [ ] Messages show: sender name, role badge (AI/system), timestamp
- [ ] Own messages are right-aligned with primary background
- [ ] Others' messages are left-aligned with surface background
- [ ] Auto-scroll to bottom on new message
- [ ] Messages persist across page refresh (stored in DB)
- [ ] Shift+Enter inserts newline (doesn't send)
- [ ] Send button disabled when empty or sending
