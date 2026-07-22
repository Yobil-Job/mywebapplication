import { useEffect, useRef, useState } from "react";
import { Send, MessageCircle, Loader2, ShieldAlert } from "lucide-react";
import { useChatMessages, useSendMessage } from "@/lib/queries";
import { useAuth } from "@/lib/auth-context";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";

export function ChatTab({ projectId }: { projectId: string }) {
  const { data: messages = [], isLoading } = useChatMessages(projectId);
  const sendMessage = useSendMessage(projectId);
  const { user } = useAuth();
  const [text, setText] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  function send(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || !user) return;
    sendMessage.mutate(trimmed, {
      onSuccess: () => setText(""),
      onError: (err) => console.error("Chat send failed:", err),
    });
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
          <div className="space-y-3 animate-pulse">
            {[1, 2, 3].map((i) => (
              <div key={i} className="flex flex-col items-start gap-1">
                <div className="h-3 w-16 rounded bg-muted/30" />
                <div className="h-10 w-48 rounded-lg bg-muted/20" />
              </div>
            ))}
          </div>
        ) : messages.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
            Start the conversation -- ask a question about project status or report progress.
          </div>
        ) : (
          <div className="space-y-4">
            {messages.map((m) => {
              if (m.sender_type === "system") {
                return <SystemMessage key={m.id} message={m} />;
              }

              const isOwn = m.sender_name === user?.name;
              return (
                <div key={m.id} className={`flex flex-col ${isOwn ? "items-end" : "items-start"}`}>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-medium text-muted-foreground">{m.sender_name}</span>
                    {m.sender_type !== "human" && (
                      <Badge
                        className={
                          m.sender_type === "ai"
                            ? "border border-info/40 bg-info/10 text-info text-[10px]"
                            : "border border-success/40 bg-success/10 text-success text-[10px]"
                        }
                      >
                        {m.sender_type}
                      </Badge>
                    )}
                    <span className="text-[10px] text-muted-foreground">
                      {new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                    </span>
                  </div>
                  <div className={`mt-1 max-w-[80%] rounded-lg px-4 py-2 text-sm leading-relaxed ${
                    isOwn
                      ? "bg-primary/90 text-primary-foreground"
                      : "bg-surface border border-border"
                  }`}>
                    {m.content}
                  </div>
                </div>
              );
            })}
            <div ref={endRef} />
          </div>
        )}
      </div>

      <form onSubmit={send} className="flex items-end gap-3 border-t border-border p-4">
        <Textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type a message..."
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
          {sendMessage.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
        </Button>
      </form>
    </div>
  );
}

function SystemMessage({ message }: { message: { id: string; content: string; created_at: string } }) {
  const lines = message.content.split("\n");
  const title = lines[0] ?? "";
  const details = lines.slice(1);

  const isHigh = title.includes("HIGH");
  const isMedium = title.includes("MEDIUM");
  const borderColor = isHigh ? "border-destructive/40" : isMedium ? "border-warning/40" : "border-success/40";
  const bgColor = isHigh ? "bg-destructive/5" : isMedium ? "bg-warning/5" : "bg-success/5";
  const iconColor = isHigh ? "text-destructive" : isMedium ? "text-warning" : "text-success";

  return (
    <div className="flex justify-center">
      <div className={`max-w-[85%] rounded-lg border ${borderColor} ${bgColor} px-4 py-3`}>
        <div className="flex items-center gap-2">
          <ShieldAlert className={`h-4 w-4 ${iconColor}`} />
          <span className="text-xs font-bold text-foreground">{title}</span>
        </div>
        {details.length > 0 && (
          <div className="mt-2 space-y-1">
            {details.map((line, i) => {
              const parts = line.split(": ");
              if (parts.length >= 2) {
                return (
                  <div key={i} className="text-xs">
                    <span className="font-semibold text-muted-foreground">{parts[0]}: </span>
                    <span className="text-foreground">{parts.slice(1).join(": ")}</span>
                  </div>
                );
              }
              return <div key={i} className="text-xs text-muted-foreground">{line}</div>;
            })}
          </div>
        )}
        <div className="mt-2 text-[10px] text-muted-foreground">
          {new Date(message.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </div>
      </div>
    </div>
  );
}
