import { FileText, X } from "lucide-react";
import type { Source } from "../lib/types";

export function SourcePanel({ source, onClose }: { source: Source; onClose: () => void }) {
  return (
    <aside className="flex h-full flex-col border-l border-white/[.06] bg-ink-900/95 backdrop-blur-xl" aria-label="Source passage">
      <div className="flex items-center justify-between border-b border-white/[.06] px-5 py-4">
        <div className="flex items-center gap-2">
          <span className="grid size-6 place-items-center rounded-md bg-violet-500/25 text-xs font-bold text-violet-200">{source.number}</span>
          <h2 className="text-sm font-semibold">Source</h2>
        </div>
        <button type="button" onClick={onClose} className="rounded-lg p-1.5 text-zinc-500 hover:bg-white/[.06] hover:text-white" aria-label="Close source">
          <X className="size-4" />
        </button>
      </div>
      <div className="scroll-thin flex-1 overflow-y-auto p-5">
        <div className="mb-4 flex items-center gap-3 rounded-xl border border-white/[.06] bg-white/[.02] p-3">
          <FileText className="size-5 text-cyan-300" />
          <div className="min-w-0">
            <p className="truncate text-sm font-medium">{source.document_title}</p>
            <p className="text-xs text-zinc-500">Page {source.page}</p>
          </div>
        </div>
        <blockquote className="whitespace-pre-wrap border-l-2 border-violet-500 pl-4 text-sm leading-relaxed text-zinc-300">{source.excerpt}</blockquote>
      </div>
    </aside>
  );
}
