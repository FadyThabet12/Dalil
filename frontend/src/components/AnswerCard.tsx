import { useState } from "react";
import type { AskResponse, ViewMode } from "../types";
import { splitCitations } from "../utils/citations";
import { statusInfo, t } from "../utils/i18n";
import { ThumbDown, ThumbUp } from "./Icons";
import { SourceCard } from "./SourceCard";

const TONE: Record<string, string> = {
  teal: "bg-[var(--teal-soft)] text-teal", gold: "bg-[var(--gold-soft)] text-gold", danger: "bg-[var(--danger-soft)] text-[var(--danger)]",
};

export function AnswerCard({ res, onFeedback, mode = "verified" }: { res: AskResponse; onFeedback: (rating: "up" | "down") => void; mode?: ViewMode }) {
  const info = statusInfo[res.status];
  const [active, setActive] = useState<number | null>(null);
  const [voted, setVoted] = useState(false);
  const [showSummarySources, setShowSummarySources] = useState(false);
  const valid = new Set(res.sources.map((s) => s.rank));
  const citedCount = res.sources.filter((s) => s.cited).length;
  const sourcesVisible = res.sources.length > 0 && (mode !== "summary" || showSummarySources);

  const open = (rank: number) => {
    setActive(rank);
    if (mode === "summary") setShowSummarySources(true);
    setTimeout(() => document.getElementById(`source-${rank}`)?.scrollIntoView?.({ behavior: "smooth", block: "center" }), 0);
  };
  const vote = (r: "up" | "down") => { onFeedback(r); setVoted(true); };

  return (
    <article aria-live="polite" className="space-y-4 text-start">
      <div className="glass rounded-3xl p-5 shadow-[var(--glow)] sm:p-6">
        <span className={`mb-3 inline-flex items-center rounded-full px-3 py-1 text-sm font-bold ${TONE[info.tone]}`}>{info.label}</span>
        <p className="prose-ar whitespace-pre-wrap text-lg">
          {res.status === "answered"
            ? splitCitations(res.answer).map((seg, i) => seg.kind === "text" ? <span key={i}>{seg.text}</span> : (
                <span key={i}>{seg.ranks.filter((r) => valid.has(r)).map((r) => (
                  <button key={r} type="button" onClick={() => open(r)} aria-label={`${t.sources} ${r}`} dir="ltr"
                    className="mx-0.5 rounded-md bg-[var(--blue-soft)] px-1.5 text-xs font-bold text-brand transition hover:bg-[var(--blue-2)] hover:text-white">S{r}</button>
                ))}</span>))
            : res.answer}
        </p>
        {res.meta.pii_masked.length > 0 && <p className="mt-2 text-xs text-muted">{t.privacyMasked}</p>}
        <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-line pt-3 text-xs text-muted">
          <span dir="ltr">{(res.meta.latency_ms / 1000).toFixed(1)} {t.seconds}</span>
          {res.meta.cached && <span className="rounded-full bg-[var(--blue-soft)] px-2 py-0.5 text-brand">{t.cached}</span>}
          <span className="flex-1" />
          {voted ? <span>{t.thanks}</span> : (<>
            <button type="button" onClick={() => vote("up")} aria-label={t.helpful} className="rounded-full p-2 hover:bg-[var(--blue-soft)]"><ThumbUp /></button>
            <button type="button" onClick={() => vote("down")} aria-label={t.notHelpful} className="rounded-full p-2 hover:bg-[var(--blue-soft)]"><ThumbDown /></button>
          </>)}
        </div>
      </div>

      {res.sources.length > 0 && (
        <section aria-label={t.sources} className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-muted">{t.sources} ({res.sources.length})</h2>
            {mode === "analysis" && <p className="text-xs text-muted">{t.analysisSummary(res.sources.length, citedCount)}</p>}
            {mode === "summary" && (
              <button type="button" className="text-sm text-brand underline" aria-expanded={showSummarySources} onClick={() => setShowSummarySources((v) => !v)}>
                {showSummarySources ? t.hideSources : t.showSources}
              </button>
            )}
          </div>
          {sourcesVisible && (
            <ul className="space-y-3">
              {res.sources.map((s) => <SourceCard key={s.passage_id} s={s} highlighted={s.rank === active} expanded={mode === "analysis"} showScoreBar={mode === "analysis"} />)}
            </ul>
          )}
        </section>
      )}
    </article>
  );
}
