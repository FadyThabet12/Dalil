export type Status = "answered" | "out_of_scope" | "insufficient_evidence" | "unsafe";
export interface Source {
  rank: number; passage_id: string; title: string | null; text: string; score: number; cited: boolean;
  source_url: string | null; source_category: string | null;
}
/** Mirrors backend/app/public_service.py `_respond` (API contract unchanged). */
export interface AskResponse {
  status: Status; answer: string; sources: Source[];
  meta: {
    cached: boolean; latency_ms: number; trace_id: string | null; model: string | null; grounding_score: number | null;
    pii_masked: string[]; prompt_version?: string | null; removed_sentences?: number;
  };
}
/** Client-side display modes over the SAME response; they never change what is sent to the API. */
export type ViewMode = "verified" | "summary" | "analysis";
export type Route = "home" | "about" | "sources" | "features";
