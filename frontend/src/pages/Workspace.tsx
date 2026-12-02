import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileSearch, Menu, Quote, ShieldCheck, Zap } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Composer } from "../components/Composer";
import { MessageView } from "../components/MessageView";
import { Sidebar } from "../components/Sidebar";
import { SourcePanel } from "../components/SourcePanel";
import { api } from "../lib/api";
import { streamAnswer } from "../lib/ask";
import { useDocuments } from "../lib/hooks";
import type { ChatMessage, Source } from "../lib/types";

const SUGGESTIONS = [
  "Summarise the key points of my documents",
  "What are the deadlines or dates mentioned?",
  "List any numbers, prices or limits",
  "What should I ask before signing this?",
];

export default function Workspace() {
  const qc = useQueryClient();
  const [params, setParams] = useSearchParams();
  const activeId = params.get("c") ? Number(params.get("c")) : null;
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [selectedDocs, setSelectedDocs] = useState<number[]>([]);
  const [source, setSource] = useState<Source | null>(null);
  const [menu, setMenu] = useState(false);
  const abort = useRef<AbortController | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const skipLoad = useRef(false);
  const docs = useDocuments();

  const conversation = useQuery({
    queryKey: ["conversation", activeId],
    queryFn: () => api<{ messages: ChatMessage[] }>(`/conversations/${activeId}`),
    enabled: activeId !== null,
  });

  useEffect(() => {
    if (skipLoad.current) {
      skipLoad.current = false;
      return;
    }
    if (activeId === null) setMessages([]);
    else if (conversation.data) setMessages(conversation.data.messages);
  }, [activeId, conversation.data]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const select = (id: number | null) => {
    abort.current?.abort();
    setSource(null);
    setMenu(false);
    setParams(id ? { c: String(id) } : {});
  };

  const patchLast = (fn: (m: ChatMessage) => ChatMessage) =>
    setMessages((all) => [...all.slice(0, -1), fn(all[all.length - 1])]);

  const send = async (question: string) => {
    setBusy(true);
    setSource(null);
    setMessages((m) => [
      ...m,
      { id: `u-${Date.now()}`, role: "user", content: question, sources: [] },
      { id: `a-${Date.now()}`, role: "assistant", content: "", sources: [], streaming: true },
    ]);
    abort.current = new AbortController();
    try {
      await streamAnswer(
        { question, conversation_id: activeId, document_ids: selectedDocs.length ? selectedDocs : undefined },
        {
          onMeta: ({ conversation_id, mode }) => {
            patchLast((m) => ({ ...m, mode }));
            if (conversation_id !== activeId) {
              skipLoad.current = true;
              setParams({ c: String(conversation_id) });
            }
          },
          onSources: (sources) => patchLast((m) => ({ ...m, sources })),
          onToken: (text) => patchLast((m) => ({ ...m, content: m.content + text })),
          onDone: (id) => patchLast((m) => ({ ...m, id, streaming: false })),
          onError: (error) => patchLast((m) => ({ ...m, error, streaming: false })),
        },
        abort.current.signal,
      );
    } catch (e) {
      if ((e as Error).name !== "AbortError") patchLast((m) => ({ ...m, error: "Connection lost.", streaming: false }));
    } finally {
      patchLast((m) => ({ ...m, streaming: false }));
      setBusy(false);
      qc.invalidateQueries({ queryKey: ["conversations"] });
    }
  };

  const toggleDoc = (id: number) => setSelectedDocs((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const scopeLabel = selectedDocs.length ? `${selectedDocs.length} selected document${selectedDocs.length > 1 ? "s" : ""}` : "all documents";
  const hasDocs = !!docs.data?.length;

  return (
    <div className="relative flex h-dvh overflow-hidden">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(50rem_30rem_at_60%_-10%,rgba(139,92,246,.18),transparent),radial-gradient(40rem_25rem_at_100%_100%,rgba(6,182,212,.10),transparent)]" />

      <div className={`fixed inset-y-0 left-0 z-30 w-80 transition-transform lg:static lg:translate-x-0 ${menu ? "translate-x-0" : "-translate-x-full"}`}>
        <Sidebar activeId={activeId} onSelect={select} selectedDocs={selectedDocs} onToggleDoc={toggleDoc} />
      </div>
      {menu && <button type="button" className="fixed inset-0 z-20 bg-black/60 lg:hidden" onClick={() => setMenu(false)} aria-label="Close menu" />}

      <main className="relative flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 px-4 py-3 lg:hidden">
          <button type="button" onClick={() => setMenu(true)} className="rounded-lg p-2 hover:bg-white/[.06]" aria-label="Open menu">
            <Menu className="size-5" />
          </button>
          <span className="font-semibold">DocMind AI</span>
        </header>

        <div className="scroll-thin flex-1 overflow-y-auto px-4 pb-6">
          {messages.length === 0 ? (
            <div className="mx-auto flex min-h-full max-w-3xl flex-col items-center justify-center py-12 text-center">
              <span className="rounded-full border border-violet-500/30 bg-violet-500/10 px-3 py-1 text-xs font-medium text-violet-200">Retrieval-Augmented Generation · Claude</span>
              <h1 className="mt-5 text-4xl font-extrabold tracking-tight sm:text-5xl">
                Chat with your <span className="bg-gradient-to-r from-violet-400 via-fuchsia-300 to-cyan-300 bg-clip-text text-transparent">documents</span>
              </h1>
              <p className="mt-4 max-w-xl text-zinc-400">Upload contracts, policies, manuals or reports. Ask questions in plain language and get answers grounded in your files, with every claim linked to its source.</p>

              <div className="mt-10 grid w-full gap-3 sm:grid-cols-3">
                {[
                  { icon: FileSearch, t: "Hybrid search", d: "BM25 keywords + semantic vectors, fused with RRF" },
                  { icon: Quote, t: "Cited answers", d: "Every claim links to the exact passage and page" },
                  { icon: ShieldCheck, t: "Private by design", d: "Your documents are isolated to your account" },
                ].map(({ icon: Icon, t, d }) => (
                  <div key={t} className="glass rounded-2xl p-4 text-left">
                    <Icon className="size-5 text-violet-300" />
                    <p className="mt-3 text-sm font-semibold">{t}</p>
                    <p className="mt-1 text-xs text-zinc-500">{d}</p>
                  </div>
                ))}
              </div>

              {hasDocs ? (
                <div className="mt-8 flex flex-wrap justify-center gap-2">
                  {SUGGESTIONS.map((s) => (
                    <button key={s} type="button" onClick={() => send(s)} className="glass flex items-center gap-2 rounded-full px-4 py-2 text-sm text-zinc-300 transition hover:border-violet-500/40 hover:text-white">
                      <Zap className="size-3.5 text-cyan-300" /> {s}
                    </button>
                  ))}
                </div>
              ) : (
                <p className="mt-8 text-sm text-zinc-500">Start by uploading a document from the sidebar.</p>
              )}
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-8 pt-8">
              {messages.map((m) => <MessageView key={m.id} message={m} onCite={setSource} />)}
              <div ref={bottom} />
            </div>
          )}
        </div>

        <div className="px-4 pb-4">
          <Composer busy={busy} scopeLabel={scopeLabel} onSend={send} onStop={() => abort.current?.abort()} />
        </div>
      </main>

      {source && (
        <div className="fixed inset-y-0 right-0 z-30 w-full max-w-sm xl:static">
          <SourcePanel source={source} onClose={() => setSource(null)} />
        </div>
      )}
    </div>
  );
}
