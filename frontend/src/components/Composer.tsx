import { ArrowUp, Square } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

interface Props {
  busy: boolean;
  scopeLabel: string;
  onSend: (text: string) => void;
  onStop: () => void;
}

export function Composer({ busy, scopeLabel, onSend, onStop }: Props) {
  const [text, setText] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [text]);

  const submit = (e?: FormEvent) => {
    e?.preventDefault();
    if (!text.trim() || busy) return;
    onSend(text.trim());
    setText("");
  };
  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <form onSubmit={submit} className="mx-auto w-full max-w-3xl">
      <div className="glass flex items-end gap-2 rounded-2xl p-2 shadow-2xl shadow-black/40 focus-within:border-violet-500/40">
        <textarea
          ref={ref}
          rows={1}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKey}
          maxLength={4000}
          placeholder="Ask anything about your documents…"
          aria-label="Your question"
          className="max-h-[200px] flex-1 resize-none bg-transparent px-3 py-2 text-[15px] outline-none placeholder:text-zinc-500"
        />
        {busy ? (
          <button type="button" onClick={onStop} className="grid size-10 place-items-center rounded-xl bg-white/10 text-white hover:bg-white/15" aria-label="Stop generating">
            <Square className="size-4 fill-current" />
          </button>
        ) : (
          <button type="submit" disabled={!text.trim()} className="btn-gradient size-10 p-0" aria-label="Send">
            <ArrowUp className="size-5" />
          </button>
        )}
      </div>
      <p className="mt-2 text-center text-[11px] text-zinc-600">Searching {scopeLabel} · Answers cite their sources, so check the passages for important decisions.</p>
    </form>
  );
}
