import { useState } from "react";
import type { Source } from "../types";
import { t } from "../utils/i18n";
import { Check } from "./Icons";

const PREVIEW = 280;

/** Renders only fields that exist in the dataset. No page numbers are ever shown. */
export function SourceCard({ s, highlighted, expanded = false, showScoreBar = false }: { s: Source; highlighted: boolean; expanded?: boolean; showScoreBar?: boolean }) {
  const [open, setOpen] = useState(false);
  const long = s.text.length > PREVIEW && !expanded;
  const full = open || expanded || !long;
  return (
    <li id={`source-${s.rank}`}
      className={`glass rounded-2xl p-4 transition ${highlighted ? "!border-[var(--blue-2)] ring-4 ring-[var(--blue-soft)]" : s.cited ? "!border-[var(--teal)]" : ""}`}>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="inline-flex h-7 min-w-7 items-center justify-center rounded-full bg-[var(--blue-2)] px-1.5 text-xs font-bold text-white" dir="ltr">S{s.rank}</span>
        {s.title && <h3 className="font-bold">{s.title}</h3>}
        <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs ${s.cited ? "bg-[var(--teal-soft)] text-teal" : "bg-[var(--blue-soft)] text-muted"}`}>
          {s.cited && <Check width={12} height={12} />}{s.cited ? t.cited : t.retrieved}
        </span>
        {s.source_category && <span className="rounded-full bg-[var(--gold-soft)] px-2 py-0.5 text-xs text-gold">{s.source_category}</span>}
      </div>
      <p className="whitespace-pre-wrap text-sm leading-8 text-ink/90">{full ? s.text : `${s.text.slice(0, PREVIEW)}…`}</p>
      {showScoreBar && (
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[var(--blue-soft)]" aria-hidden>
          <div className="h-full rounded-full bg-gradient-to-l from-teal to-brand" style={{ width: `${Math.max(2, Math.min(100, s.score * 100))}%` }} />
        </div>
      )}
      <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-muted">
        {long && <button type="button" className="text-brand underline" onClick={() => setOpen(!open)}>{open ? t.showLess : t.showMore}</button>}
        <span dir="ltr">{t.score}: {s.score.toFixed(3)}</span>
        {s.source_url && <a className="truncate text-brand underline" dir="ltr" href={s.source_url} target="_blank" rel="noopener noreferrer">{s.source_url}</a>}
      </div>
    </li>
  );
}
