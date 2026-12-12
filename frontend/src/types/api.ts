export interface User { id: number; email: string; full_name: string; role: string }
export interface Source {
  passage_id: string; rank: number; score: number; cited: boolean; text: string;
  title: string | null; metadata: Record<string, unknown>;
}
export interface Message {
  id: number; role: "user" | "assistant"; content: string; insufficient_evidence: boolean;
  sources: Source[]; created_at: string;
}
export interface Conversation { id: number; title: string; created_at: string; updated_at: string }
export interface ConversationDetail extends Conversation { messages: Message[] }
export interface AskResponse { conversation_id: number; title: string; user_message: Message; assistant_message: Message }
export interface SourcePassage {
  passage_id: string; title: string | null; text: string; source_url: string | null;
  source_category: string | null; dataset_revision: string | null;
}
