# Phase 9 — AI Assistant

> Context-aware AI chatbot grounded in project data — answers questions about status, risks, timeline, budget.

## Overview

This phase rewrites 1 file. The AI assistant is a separate view from team chat — it's a dedicated "ask the AI" interface. The backend builds rich project context from 6+ database tables and sends it to GPT-4o. The AI responds with grounded answers and the conversation is persisted in `ai_conversations` / `ai_messages` tables.

## Steps

### Step 9.1 — Rewrite `src/features/project/AssistantTab.tsx`

Replace mock data with React Query hooks.

**Changes:**

#### Imports
```tsx
import { useState, useRef, useEffect } from "react";
import { Bot, Send, Loader2, User, Sparkles } from "lucide-react";
import { useAiConversations, useAiMessage } from "@/lib/queries";
import { useAuth } from "@/lib/auth-context";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
```

#### AssistantTab Component
```tsx
const SUGGESTIONS = [
  "What's the current project status?",
  "Which phase has the highest risk?",
  "Are we on schedule?",
  "What's the budget breakdown?",
  "Summarize recent progress reports",
  "What corrective actions are recommended?",
];

export function AssistantTab({ projectId }: { projectId: string }) {
  const { data: conversations = [] } = useAiConversations(projectId);
  const sendMessage = useAiMessage(projectId);
  const { user } = useAuth();
  const [text, setText] = useState("");
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; content: string }>>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  // Load messages when a conversation is selected
  useEffect(() => {
    if (!activeConversationId) {
      setMessages([]);
      return;
    }
    const conv = conversations.find((c) => c.id === activeConversationId);
    if (conv) {
      setMessages(conv.messages.map((m) => ({ role: m.role as "user" | "assistant", content: m.content })));
    }
  }, [activeConversationId, conversations]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function send(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed) return;

    const userMsg = { role: "user" as const, content: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    setText("");

    sendMessage.mutate(
      {
        question: trimmed,
        conversation_id: activeConversationId ?? undefined,
      },
      {
        onSuccess: (resp) => {
          setMessages((prev) => [...prev, { role: "assistant", content: resp.answer }]);
          setActiveConversationId(resp.conversation_id);
        },
        onError: (err) => {
          setMessages((prev) => [
            ...prev,
            { role: "assistant", content: "Sorry, I couldn't process that question. Please try again." },
          ]);
        },
      }
    );
  }

  function askSuggestion(q: string) {
    setText(q);
  }

  return (
    <div className="glass-card flex h-[60vh] flex-col">
      <div className="flex items-center gap-2 border-b border-border px-5 py-3">
        <Sparkles className="h-4 w-4 text-primary" />
        <h2 className="font-display text-lg font-semibold">AI Assistant</h2>
        {conversations.length > 0 && (
          <Badge variant="outline" className="ml-2 text-[10px]">
            {conversations.length} conversation{conversations.length !== 1 ? "s" : ""}
          </Badge>
        )}
      </div>

      {/* Conversation history sidebar (horizontal tabs) */}
      {conversations.length > 0 && (
        <div className="flex gap-2 border-b border-border px-5 py-2 overflow-x-auto">
          <button
            onClick={() => setActiveConversationId(null)}
            className={`whitespace-nowrap rounded-full px-3 py-1 text-xs ${
              activeConversationId === null ? "bg-primary/15 text-primary" : "bg-surface text-muted-foreground hover:bg-muted"
            }`}
          >
            New chat
          </button>
          {conversations.map((c) => (
            <button
              key={c.id}
              onClick={() => setActiveConversationId(c.id)}
              className={`whitespace-nowrap rounded-full px-3 py-1 text-xs ${
                activeConversationId === c.id ? "bg-primary/15 text-primary" : "bg-surface text-muted-foreground hover:bg-muted"
              }`}
            >
              {c.title ?? `Chat ${new Date(c.created_at).toLocaleDateString()}`}
            </button>
          ))}
        </div>
      )}

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-5 py-4">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-4">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/15">
              <Bot className="h-8 w-8 text-primary" />
            </div>
            <div className="text-center">
              <h3 className="font-display text-lg font-semibold">Ask about your project</h3>
              <p className="mt-1 max-w-sm text-sm text-muted-foreground">
                The AI has context from your WBS phases, schedule, budget, reports, and risk assessments.
              </p>
            </div>
            <div className="mt-2 flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((q) => (
                <button
                  key={q}
                  onClick={() => askSuggestion(q)}
                  className="rounded-full border border-border bg-surface px-3 py-1.5 text-xs text-muted-foreground hover:bg-muted hover:text-foreground"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {messages.map((m, i) => (
              <div key={i} className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                {m.role === "assistant" && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15">
                    <Bot className="h-4 w-4 text-primary" />
                  </div>
                )}
                <div className={`max-w-[75%] rounded-lg px-4 py-2.5 text-sm leading-relaxed ${
                  m.role === "user"
                    ? "bg-primary/90 text-primary-foreground"
                    : "bg-surface border border-border"
                }`}>
                  <p className="whitespace-pre-wrap">{m.content}</p>
                </div>
                {m.role === "user" && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-muted">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))}
            {sendMessage.isPending && (
              <div className="flex gap-3">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15">
                  <Loader2 className="h-4 w-4 animate-spin text-primary" />
                </div>
                <div className="rounded-lg border border-border bg-surface px-4 py-3 text-sm text-muted-foreground">
                  Thinking…
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>
        )}
      </div>

      {/* Input area */}
      <form onSubmit={send} className="flex items-end gap-3 border-t border-border p-4">
        <Textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Ask the AI assistant…"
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

---

## AI Context Pipeline

When a user asks a question, the backend:

1. Creates/reuses an `ai_conversations` record
2. Builds project context from 6 tables: project info, WBS phases, milestones, latest report, latest risk, baseline stats
3. Sends context + conversation history + new question to GPT-4o
4. AI response is grounded in real project data
5. Response stored in `ai_messages` table
6. Returned to frontend for display

---

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] Empty state: bot icon, "Ask about your project" heading, 6 suggestion buttons
- [ ] Click suggestion → text appears in input
- [ ] Type question → press Enter or Send → user message appears
- [ ] Loading spinner shows "Thinking…" while AI responds
- [ ] AI response appears with bot icon, properly formatted
- [ ] Conversation history loads on page refresh
- [ ] Multiple conversations shown as horizontal tabs
- [ ] Can switch between conversations
- [ ] "New chat" tab starts fresh conversation
- [ ] Shift+Enter inserts newline
- [ ] Send button disabled while AI is responding
- [ ] Error message shown if AI fails
