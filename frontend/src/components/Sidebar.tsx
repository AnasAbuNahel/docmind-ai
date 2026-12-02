import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogOut, MessageSquare, Plus, Trash2 } from "lucide-react";
import { useAuth } from "../context/Auth";
import { api } from "../lib/api";
import type { Conversation, Health } from "../lib/types";
import { Documents } from "./Documents";
import { Logo } from "./Logo";

interface Props {
  activeId: number | null;
  onSelect: (id: number | null) => void;
  selectedDocs: number[];
  onToggleDoc: (id: number) => void;
}

export function Sidebar({ activeId, onSelect, selectedDocs, onToggleDoc }: Props) {
  const { user, signOut } = useAuth();
  const qc = useQueryClient();
  const convs = useQuery({ queryKey: ["conversations"], queryFn: async () => (await api<{ conversations: Conversation[] }>("/conversations")).conversations });
  const health = useQuery({ queryKey: ["health"], queryFn: () => api<Health>("/health"), staleTime: Infinity });
  const remove = useMutation({
    mutationFn: (id: number) => api(`/conversations/${id}`, { method: "DELETE" }),
    onSuccess: (_d, id) => {
      qc.invalidateQueries({ queryKey: ["conversations"] });
      if (id === activeId) onSelect(null);
    },
  });

  return (
    <aside className="flex h-full w-full flex-col gap-5 border-r border-white/[.06] bg-ink-900/80 p-4">
      <div className="flex items-center gap-3 px-1">
        <Logo />
        <div>
          <p className="font-bold tracking-tight">DocMind <span className="bg-gradient-to-r from-violet-400 to-cyan-300 bg-clip-text text-transparent">AI</span></p>
          <p className="text-[11px] text-zinc-500">{health.data?.ai === "claude" ? "Powered by Claude" : "Demo mode · retrieval only"}</p>
        </div>
      </div>

      <button type="button" onClick={() => onSelect(null)} className="btn-gradient w-full">
        <Plus className="size-4" /> New chat
      </button>

      <div className="scroll-thin -mx-1 min-h-0 flex-1 space-y-6 overflow-y-auto px-1">
        <section>
          <h2 className="mb-2 px-1 text-[11px] font-bold uppercase tracking-[.14em] text-zinc-500">Conversations</h2>
          {convs.data?.length ? (
            <ul className="space-y-0.5">
              {convs.data.map((c) => (
                <li key={c.id} className="group relative">
                  <button type="button" onClick={() => onSelect(c.id)} className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-2 pr-8 text-left text-sm transition ${c.id === activeId ? "bg-white/[.08] text-white" : "text-zinc-400 hover:bg-white/[.04] hover:text-zinc-200"}`}>
                    <MessageSquare className="size-4 shrink-0 opacity-60" />
                    <span className="truncate">{c.title}</span>
                  </button>
                  <button type="button" onClick={() => remove.mutate(c.id)} className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded p-1 text-zinc-600 opacity-0 hover:text-rose-400 group-hover:opacity-100 focus:opacity-100" aria-label={`Delete conversation ${c.title}`}>
                    <Trash2 className="size-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="px-1 text-xs text-zinc-600">No conversations yet.</p>
          )}
        </section>
        <Documents selected={selectedDocs} onToggle={onToggleDoc} />
      </div>

      <div className="flex items-center gap-3 rounded-xl border border-white/[.06] bg-white/[.02] p-2.5">
        <span className="grid size-8 place-items-center rounded-lg bg-violet-500/20 text-sm font-bold text-violet-200">{(user?.name || user?.email || "?")[0].toUpperCase()}</span>
        <p className="min-w-0 flex-1 truncate text-xs text-zinc-400">{user?.email}</p>
        <button type="button" onClick={signOut} className="rounded-lg p-1.5 text-zinc-500 hover:bg-white/[.06] hover:text-white" aria-label="Sign out">
          <LogOut className="size-4" />
        </button>
      </div>
    </aside>
  );
}
