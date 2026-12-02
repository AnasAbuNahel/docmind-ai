export interface User {
  id: number;
  email: string;
  name: string;
}

export interface DocumentInfo {
  id: number;
  title: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  pages: number;
  chunk_count: number;
  semantic: boolean;
  created_at: string;
}

export interface Source {
  number: number;
  chunk_id: number;
  document_id: number;
  document_title: string;
  page: number;
  excerpt: string;
}

export interface ChatMessage {
  id: number | string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  mode?: "claude" | "demo";
  streaming?: boolean;
  error?: string;
}

export interface Conversation {
  id: number;
  title: string;
  updated_at: string;
}

export interface Health {
  status: string;
  ai: "claude" | "demo";
  semantic_search: boolean;
}
