import { useQuery } from "@tanstack/react-query";
import { api } from "../../services/api";
import type { Source } from "../../types/api";
import { t } from "../../utils/i18n";
import { Spinner } from "../../components/ui";

/** Shows the evidence behind an answer. Only fields that exist in the dataset are rendered. */
export function SourcePanel({ sources, selectedRank, onSelect, onClose }: {
  sources: Source[]; selectedRank: number | null; onSelect: (rank: number) => void; onClose: () => void;
}) {
  const sel = sources.find((s) => s.rank === selectedRank) ?? sources[0];
  const detail = useQuery({ queryKey: ["source", sel?.passage_id], queryFn: () => api.source(sel!.passage_id), enabled: !!sel, retry: false });

  return (
    <aside aria-label={t.sources} className="flex h-full w-full flex-col border-s border-slate-200 bg-white md:w-96">
      <header className="flex items-center justify-between border-b px-4 py-3">
        <h2 className="font-semibold">{t.sources}</h2>
        <button onClick={onClose} aria-label={t.cancel} className="rounded p-1 text-slate-500 hover:bg-slate-100">✕</button>
      </header>
      {sources.length === 0 ? <p className="p-4 text-sm text-slate-500">{t.noSources}</p> : (
        <>
          <ul className="flex flex-wrap gap-2 border-b p-3">
            {sources.map((s) => (
              <li key={s.passage_id}>
                <button onClick={() => onSelect(s.rank)} aria-pressed={s.rank === sel?.rank}
                  className={`rounded-full px-3 py-1 text-xs ${s.rank === sel?.rank ? "bg-brand-600 text-white" : "bg-slate-100 hover:bg-slate-200"}`}>
                  S{s.rank} {s.cited ? "✓" : ""}
                </button>
              </li>
            ))}
          </ul>
          {sel && (
            <div className="flex-1 space-y-3 overflow-y-auto p-4 text-sm">
              <span className={`inline-block rounded-full px-2 py-0.5 text-xs ${sel.cited ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-600"}`}>{sel.cited ? t.cited : t.retrieved}</span>
              {(detail.data?.title ?? sel.title) && <h3 className="font-semibold">{detail.data?.title ?? sel.title}</h3>}
              <p className="whitespace-pre-wrap leading-7">{detail.data?.text ?? sel.text}</p>
              <dl className="space-y-1 rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
                <div className="flex justify-between gap-2"><dt>{t.passageId}</dt><dd dir="ltr" className="font-mono">{sel.passage_id}</dd></div>
                <div className="flex justify-between gap-2"><dt>{t.score}</dt><dd dir="ltr">{sel.score.toFixed(3)}</dd></div>
                {detail.data?.source_category && <div className="flex justify-between gap-2"><dt>{t.category}</dt><dd>{detail.data.source_category}</dd></div>}
                {detail.data?.source_url && <div className="flex justify-between gap-2"><dt>{t.url}</dt><dd dir="ltr" className="truncate"><a className="text-brand-600 underline" href={detail.data.source_url} target="_blank" rel="noopener noreferrer">{detail.data.source_url}</a></dd></div>}
              </dl>
              {detail.isLoading && <Spinner />}
            </div>
          )}
        </>
      )}
    </aside>
  );
}
