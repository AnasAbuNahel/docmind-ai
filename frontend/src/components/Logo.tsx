export function Logo({ size = "size-9" }: { size?: string }) {
  return (
    <span className={`grid ${size} place-items-center rounded-xl bg-gradient-to-br from-violet-500 to-cyan-400 shadow-lg shadow-violet-900/50`}>
      <svg viewBox="0 0 32 32" className="size-5" aria-hidden>
        <path d="M10 8h5a8 8 0 0 1 0 16h-5z" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}
