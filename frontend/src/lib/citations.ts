/** Converts the model's [n] citation markers into markdown links the UI renders as chips. */
export function linkCitations(text: string, sourceCount: number): string {
  return text.replace(/\[(\d{1,2})\](?!\()/g, (match, n: string) => {
    const num = Number(n);
    return num >= 1 && num <= sourceCount ? `[${num}](#cite-${num})` : match;
  });
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / 1024 ** 2).toFixed(1)} MB`;
}
