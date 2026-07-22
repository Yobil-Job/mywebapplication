import { useState, useRef, useEffect } from "react";
import { Bot, Send, Loader2, User, Sparkles } from "lucide-react";
import { useAiConversations, useAiMessage } from "@/lib/queries";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";

const SUGGESTIONS = [
  "What's the current project status?",
  "Which phase has the highest risk?",
  "Are we on schedule?",
  "What's the budget breakdown?",
  "Summarize recent progress reports",
  "What corrective actions are recommended?",
];

function parseMarkdown(text: string): React.ReactNode[] {
  const lines = text.split("\n");
  const elements: React.ReactNode[] = [];
  let inCodeBlock = false;
  let codeLines: string[] = [];
  let codeKey = 0;
  let inTable = false;
  let tableRows: string[][] = [];

  function flushTable() {
    if (tableRows.length === 0) return;
    const header = tableRows[0];
    const body = tableRows.slice(2); // skip separator row
    elements.push(
      <div key={`tbl-${codeKey++}`} className="my-2 overflow-x-auto rounded-md border border-border">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-border bg-surface/60">
              {header.map((cell, ci) => (
                <th key={ci} className="px-3 py-1.5 text-left font-semibold text-foreground">{cell.trim()}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {body.map((row, ri) => (
              <tr key={ri} className="border-b border-border/50 last:border-0">
                {row.map((cell, ci) => (
                  <td key={ci} className="px-3 py-1.5 text-muted-foreground">{renderInline(cell.trim())}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>,
    );
    tableRows = [];
    inTable = false;
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // ── Code block ──
    if (line.startsWith("```")) {
      if (inCodeBlock) {
        elements.push(
          <pre key={`code-${codeKey++}`} className="my-2 overflow-x-auto rounded-md border border-border bg-surface/80 p-3 font-mono text-xs">
            <code>{codeLines.join("\n")}</code>
          </pre>,
        );
        codeLines = [];
        inCodeBlock = false;
      } else {
        if (inTable) flushTable();
        inCodeBlock = true;
      }
      continue;
    }

    if (inCodeBlock) {
      codeLines.push(line);
      continue;
    }

    // ── Table ──
    const tableMatch = line.match(/^\|(.+)\|$/);
    if (tableMatch) {
      if (!inTable) inTable = true;
      const cells = tableMatch[1].split("|").map((c) => c.trim());
      const isSeparator = cells.every((c) => /^[-:]+$/.test(c));
      if (!isSeparator) tableRows.push(cells);
      continue;
    } else if (inTable) {
      flushTable();
    }

    // ── Horizontal rule ──
    if (/^[-*_]{3,}\s*$/.test(line.trim())) {
      elements.push(<hr key={i} className="my-3 border-border" />);
      continue;
    }

    // ── Empty line ──
    if (line.trim() === "") {
      elements.push(<div key={`br-${i}`} className="h-2" />);
      continue;
    }

    // ── Headings ──
    if (line.startsWith("### ")) {
      elements.push(<h4 key={i} className="mt-3 mb-1 text-sm font-bold text-foreground">{renderInline(line.slice(4))}</h4>);
    } else if (line.startsWith("## ")) {
      elements.push(<h3 key={i} className="mt-4 mb-1 text-base font-bold text-foreground">{renderInline(line.slice(3))}</h3>);
    } else if (line.startsWith("# ")) {
      elements.push(<h2 key={i} className="mt-4 mb-1 text-lg font-bold text-foreground">{renderInline(line.slice(2))}</h2>);
    }
    // ── Unordered list ──
    else if (line.match(/^[-*]\s/)) {
      elements.push(
        <div key={i} className="flex gap-2 py-0.5 pl-2">
          <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />
          <span className="text-sm">{renderInline(line.replace(/^[-*]\s/, ""))}</span>
        </div>,
      );
    }
    // ── Ordered list ──
    else if (line.match(/^\d+\.\s/)) {
      const num = line.match(/^(\d+)\.\s/)?.[1] ?? "";
      elements.push(
        <div key={i} className="flex gap-2 py-0.5 pl-2">
          <span className="shrink-0 font-mono text-xs font-bold text-primary">{num}.</span>
          <span className="text-sm">{renderInline(line.replace(/^\d+\.\s/, ""))}</span>
        </div>,
      );
    }
    // ── Blockquote ──
    else if (line.startsWith("> ")) {
      elements.push(
        <div key={i} className="my-1 border-l-2 border-primary/40 pl-3 text-sm italic text-muted-foreground">
          {renderInline(line.slice(2))}
        </div>,
      );
    }
    // ── Plain paragraph ──
    else {
      elements.push(<p key={i} className="text-sm leading-relaxed">{renderInline(line)}</p>);
    }
  }

  if (inCodeBlock && codeLines.length > 0) {
    elements.push(
      <pre key="code-end" className="my-2 overflow-x-auto rounded-md border border-border bg-surface/80 p-3 font-mono text-xs">
        <code>{codeLines.join("\n")}</code>
      </pre>,
    );
  }
  if (inTable) flushTable();

  return elements;
}

function renderInline(text: string): React.ReactNode {
  const parts: React.ReactNode[] = [];
  const regex = /(\*\*(.+?)\*\*|__(.+?)__|`(.+?)`|\*(.+?)\*|~~(.+?)~~)/g;
  let lastIndex = 0;
  let match;
  let key = 0;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    if (match[2] || match[3]) {
      parts.push(<strong key={key++} className="font-semibold text-foreground">{match[2] || match[3]}</strong>);
    } else if (match[4]) {
      parts.push(
        <code key={key++} className="rounded border border-border bg-surface/80 px-1.5 py-0.5 font-mono text-xs text-primary">
          {match[4]}
        </code>,
      );
    } else if (match[5]) {
      parts.push(<em key={key++} className="italic text-muted-foreground">{match[5]}</em>);
    } else if (match[6]) {
      parts.push(<del key={key++} className="text-muted-foreground/60 line-through">{match[6]}</del>);
    }
    lastIndex = match.index + match[0].length;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }

  return parts.length === 0 ? text : <>{parts}</>;
}

export function AssistantTab({ projectId }: { projectId: string }) {
  const { data: convData } = useAiConversations(projectId);
  const sendMessage = useAiMessage(projectId);
  const [text, setText] = useState("");
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; content: string }>>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  function send(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed) return;

    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setText("");

    sendMessage.mutate(trimmed, {
      onSuccess: (resp) => {
        setMessages((prev) => [...prev, { role: "assistant", content: resp.assistant_message.content }]);
        setActiveConversationId(resp.conversation_id);
      },
      onError: () => {
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: "Sorry, I couldn't process that question. Please try again." },
        ]);
      },
    });
  }

  const lastAssistantIdx = (() => {
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].role === "assistant") return i;
    }
    return -1;
  })();

  const followUpSuggestions = [
    "Tell me more about the risks",
    "What should I focus on next?",
    "Give me a summary for the client",
  ];

  return (
    <div className="glass-card flex h-[60vh] flex-col">
      <div className="flex items-center gap-2 border-b border-border px-5 py-3">
        <Sparkles className="h-4 w-4 text-primary" />
        <h2 className="font-display text-lg font-semibold">AI Assistant</h2>
      </div>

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
                  onClick={() => setText(q)}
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
                <div className={`max-w-[75%] rounded-lg px-4 py-2.5 ${
                  m.role === "user"
                    ? "bg-primary/90 text-primary-foreground"
                    : "bg-surface border border-border"
                }`}>
                  {m.role === "assistant" ? (
                    <div className="space-y-1">{parseMarkdown(m.content)}</div>
                  ) : (
                    <p className="whitespace-pre-wrap text-sm leading-relaxed">{m.content}</p>
                  )}
                </div>
                {m.role === "user" && (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-muted">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))}

            {lastAssistantIdx >= 0 && !sendMessage.isPending && (
              <div className="flex gap-3">
                <div className="h-8 w-8 shrink-0" />
                <div className="flex flex-wrap gap-2">
                  {followUpSuggestions.map((q) => (
                    <button
                      key={q}
                      onClick={() => {
                        setMessages((prev) => [...prev, { role: "user", content: q }]);
                        sendMessage.mutate(q, {
                          onSuccess: (resp) => {
                            setMessages((prev) => [...prev, { role: "assistant", content: resp.assistant_message.content }]);
                          },
                          onError: () => {
                            setMessages((prev) => [...prev, { role: "assistant", content: "Sorry, I couldn't process that. Please try again." }]);
                          },
                        });
                      }}
                      className="rounded-full border border-border bg-surface px-3 py-1.5 text-xs text-muted-foreground hover:bg-muted hover:text-foreground"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {sendMessage.isPending && (
              <div className="flex gap-3">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/15">
                  <Loader2 className="h-4 w-4 animate-spin text-primary" />
                </div>
                <div className="rounded-lg border border-border bg-surface px-4 py-3 text-sm text-muted-foreground">
                  Thinking...
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>
        )}
      </div>

      <form onSubmit={send} className="flex items-end gap-3 border-t border-border p-4">
        <Textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Ask the AI assistant..."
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
