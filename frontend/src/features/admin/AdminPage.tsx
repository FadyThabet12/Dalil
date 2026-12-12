import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api, errorText } from "../../services/api";
import { t } from "../../utils/i18n";
import { ErrorBanner, Spinner } from "../../components/ui";

function Card({ title, q }: { title: string; q: { isLoading: boolean; isError: boolean; error: unknown; data?: Record<string, unknown> } }) {
  return (
    <section className="rounded-2xl border bg-white p-4 shadow-sm">
      <h2 className="mb-2 font-semibold">{title}</h2>
      {q.isLoading ? <Spinner /> : q.isError ? <ErrorBanner>{errorText(q.error, t)}</ErrorBanner>
        : <pre dir="ltr" className="max-h-96 overflow-auto rounded-xl bg-slate-50 p-3 text-xs">{JSON.stringify(q.data, null, 2)}</pre>}
    </section>
  );
}

/** Renders exactly what the backend returns: no placeholder values. */
export function AdminPage() {
  const status = useQuery({ queryKey: ["admin", "rag-status"], queryFn: () => api.admin("rag-status"), retry: false });
  const evaluation = useQuery({ queryKey: ["admin", "evaluation"], queryFn: () => api.admin("evaluation"), retry: false });
  const metrics = useQuery({ queryKey: ["admin", "metrics"], queryFn: () => api.admin("metrics"), retry: false, refetchInterval: 15000 });
  return (
    <div className="mx-auto max-w-5xl space-y-4 p-4">
      <header className="flex items-center justify-between"><h1 className="text-xl font-bold">{t.admin}</h1><Link className="text-brand-600 underline" to="/">←</Link></header>
      <div className="grid gap-4 md:grid-cols-2">
        <Card title="RAG / Index / LLM" q={status} />
        <Card title="System metrics & feedback" q={metrics} />
      </div>
      <Card title="Evaluation reports" q={evaluation} />
    </div>
  );
}
