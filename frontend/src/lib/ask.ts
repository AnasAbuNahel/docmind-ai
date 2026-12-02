import { apiBase, csrfHeaders, refreshSession } from "./api";
import { SseParser } from "./sse";
import type { Source } from "./types";

export interface AskHandlers {
  onMeta: (meta: { conversation_id: number; mode: "claude" | "demo" }) => void;
  onSources: (sources: Source[]) => void;
  onToken: (text: string) => void;
  onDone: (messageId: number) => void;
  onError: (message: string) => void;
}

export async function streamAnswer(
  body: { question: string; conversation_id?: number | null; document_ids?: number[] },
  handlers: AskHandlers,
  signal?: AbortSignal,
  retried = false,
): Promise<void> {
  const res = await fetch(`${apiBase}/conversations/ask`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream", ...csrfHeaders() },
    body: JSON.stringify(body),
    signal,
  });
  if (res.status === 401 && !retried && (await refreshSession())) {
    return streamAnswer(body, handlers, signal, true);
  }
  if (!res.ok || !res.body) {
    const data = await res.json().catch(() => ({}));
    handlers.onError(data.error ?? "Could not get an answer.");
    return;
  }
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  const parser = new SseParser();
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    for (const { event, data } of parser.push(value)) {
      if (event === "meta") handlers.onMeta(data as Parameters<AskHandlers["onMeta"]>[0]);
      else if (event === "sources") handlers.onSources((data as { sources: Source[] }).sources);
      else if (event === "token") handlers.onToken((data as { text: string }).text);
      else if (event === "done") handlers.onDone((data as { message_id: number }).message_id);
      else if (event === "error") handlers.onError((data as { error: string }).error);
    }
  }
}
