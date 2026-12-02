import { AlertTriangle, BookOpen } from "lucide-react";
import Markdown from "react-markdown";
import { linkCitations } from "../lib/citations";
import type { ChatMessage, Source } from "../lib/types";
import { Logo } from "./Logo";

interface Props {
  message: ChatMessage;
  onCite: (source: Source) => void;
}

export function MessageView({ message, onCite }: Props) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <p className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-md bg-gradient-to-br from-violet-600 to-violet-700 px-4 py-2.5 text-[15px] leading-relaxed text-white shadow-lg shadow-violet-950/40">
          {message.content}
        </p>
      </div>
    );
  }
  const byNumber = new Map(message.sources.map((s) => [s.number, s]));
  const used = message.sources.filter((s) => message.content.includes(`[${s.number}]`));

  return (
    <div className="flex gap-3">
      <div className="mt-0.5 shrink-0"><Logo size="size-8" /></div>
      <div className="min-w-0 flex-1">
        {message.error ? (
          <p className="flex items-center gap-2 rounded-xl bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            <AlertTriangle className="size-4" /> {message.error}
          </p>
        ) : (
          <div className={`prose prose-invert prose-sm max-w-none prose-p:leading-relaxed prose-li:my-0.5 sm:prose-base ${message.streaming ? "cursor" : ""}`}>
            {message.content ? (
              <Markdown
                components={{
                  a: ({ href, children }) => {
                    const m = href?.match(/^#cite-(\d+)$/);
                    const src = m ? byNumber.get(Number(m[1])) : undefined;
                    if (src)
                      return (
                        <button type="button" onClick={() => onCite(src)} title={`${src.document_title} · p.${src.page}`} className="mx-0.5 inline-grid h-5 min-w-5 -translate-y-0.5 place-items-center rounded-md bg-violet-500/20 px-1 align-middle text-[11px] font-bold text-violet-200 no-underline transition hover:bg-violet-500/40">
                          {children}
                        </button>
                      );
                    return <a href={href} target="_blank" rel="noreferrer noopener">{children}</a>;
                  },
                }}
              >
                {linkCitations(message.content, message.sources.length)}
              </Markdown>
            ) : (
              <p className="flex items-center gap-2 text-zinc-400">
                <span className="flex gap-1">{[0, 1, 2].map((i) => <span key={i} className="size-1.5 animate-bounce rounded-full bg-violet-400" style={{ animationDelay: `${i * 120}ms` }} />)}</span>
                Searching your documents…
              </p>
            )}
          </div>
        )}
        {!message.streaming && used.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {used.map((s) => (
              <button key={s.number} type="button" onClick={() => onCite(s)} className="glass flex max-w-64 items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-xs text-zinc-300 transition hover:border-violet-500/40">
                <span className="grid size-5 shrink-0 place-items-center rounded bg-violet-500/20 font-bold text-violet-200">{s.number}</span>
                <BookOpen className="size-3.5 shrink-0 text-zinc-500" />
                <span className="truncate">{s.document_title}</span>
                <span className="shrink-0 text-zinc-500">p.{s.page}</span>
              </button>
            ))}
          </div>
        )}
        {message.mode === "demo" && !message.streaming && (
          <p className="mt-2 text-[11px] text-zinc-600">Demo mode: add an Anthropic API key on the server for full AI answers.</p>
        )}
      </div>
    </div>
  );
}
