import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, FileText, Loader2, Sparkles, Trash2, UploadCloud } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { api, ApiError } from "../lib/api";
import { formatBytes } from "../lib/citations";
import { useDocuments } from "../lib/hooks";
import type { DocumentInfo } from "../lib/types";

interface Props {
  selected: number[];
  onToggle: (id: number) => void;
}

export function Documents({ selected, onToggle }: Props) {
  const qc = useQueryClient();
  const docs = useDocuments();
  const input = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const upload = useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return api<{ document: DocumentInfo }>("/documents", { method: "POST", form });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
    onError: (e) => setError(e instanceof ApiError ? e.message : "Upload failed"),
  });
  const remove = useMutation({
    mutationFn: (id: number) => api(`/documents/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });

  const handleFiles = (files: FileList | null) => {
    setError(null);
    Array.from(files ?? []).forEach((f) => upload.mutate(f));
  };
  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDrag(false);
    handleFiles(e.dataTransfer.files);
  };

  return (
    <section>
      <div className="mb-2 flex items-center justify-between px-1">
        <h2 className="text-[11px] font-bold uppercase tracking-[.14em] text-zinc-500">Knowledge base</h2>
        {!!selected.length && <span className="text-[11px] text-violet-300">{selected.length} in scope</span>}
      </div>
      <button
        type="button"
        onClick={() => input.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={onDrop}
        className={`flex w-full flex-col items-center gap-1 rounded-xl border border-dashed px-3 py-4 text-center text-xs transition ${drag ? "border-violet-400 bg-violet-500/10" : "border-white/10 hover:border-violet-500/50 hover:bg-white/[.03]"}`}
      >
        {upload.isPending ? <Loader2 className="size-5 animate-spin text-violet-400" /> : <UploadCloud className="size-5 text-violet-400" />}
        <span className="font-medium text-zinc-300">{upload.isPending ? "Indexing…" : "Drop files or click to upload"}</span>
        <span className="text-zinc-500">PDF, TXT, MD · up to 10 MB</span>
      </button>
      <input ref={input} type="file" accept=".pdf,.txt,.md" multiple hidden onChange={(e) => handleFiles(e.target.files)} />
      {error && <p role="alert" className="mt-2 rounded-lg bg-rose-500/10 px-3 py-2 text-xs text-rose-300">{error}</p>}

      <ul className="mt-3 space-y-1">
        {docs.data?.map((d) => {
          const on = selected.includes(d.id);
          return (
            <li key={d.id} className="group flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-white/[.04]">
              <button type="button" onClick={() => onToggle(d.id)} aria-pressed={on} aria-label={`Limit questions to ${d.title}`} className={`grid size-4 shrink-0 place-items-center rounded border ${on ? "border-violet-400 bg-violet-500" : "border-white/20"}`}>
                {on && <Check className="size-3 text-white" />}
              </button>
              <FileText className="size-4 shrink-0 text-zinc-500" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm text-zinc-200">{d.title}</p>
                <p className="flex items-center gap-1 text-[11px] text-zinc-500">
                  {d.pages} pg · {d.chunk_count} chunks · {formatBytes(d.size_bytes)}
                  {d.semantic && <Sparkles className="size-3 text-cyan-400" aria-label="Semantic search enabled" />}
                </p>
              </div>
              <button type="button" onClick={() => remove.mutate(d.id)} className="rounded p-1 text-zinc-600 opacity-0 transition hover:text-rose-400 group-hover:opacity-100 focus:opacity-100" aria-label={`Delete ${d.title}`}>
                <Trash2 className="size-3.5" />
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
