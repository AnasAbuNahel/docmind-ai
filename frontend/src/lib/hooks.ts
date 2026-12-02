import { useQuery } from "@tanstack/react-query";
import { api } from "./api";
import type { DocumentInfo } from "./types";

export function useDocuments() {
  return useQuery({ queryKey: ["documents"], queryFn: async () => (await api<{ documents: DocumentInfo[] }>("/documents")).documents });
}
