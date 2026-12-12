import { useState } from "react";
import { api } from "../../services/api";
import type { Message } from "../../types/api";
import { splitCitations } from "../../utils/citations";
import { t } from "../../utils/i18n";

export function MessageBubble({ m, onOpenSource }: { m: Message; onOpenSource: (m: Message, rank: number) => void }) {
  const isUser = m.role === "user";
  const [voted, setVoted] = useState<1 | -1 | null>(null);
  async function vote(r: 1 | -1) { try { await api.feedback(m.id, r); setVoted(r); } catch { /* shown as unchanged */ } }
  const valid = new Set(m.sources.map((s) => s.rank));

  return (
    <div className={`flex ${isUser ? "justify-start" : "justify-end"}`}>
      <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-7 shadow-sm ${isUser ? "bg-brand-600 text-white" : "border border-slate-200 bg-white"}`}>
        {isUser || m.insufficient_evidence ? (
          <p className={`whitespace-pre-wrap ${m.insufficient_evidence ? "text-amber-700" : ""}`}>{m.content}</p>
        ) : (
          <p className="whitespace-pre-wrap">
            {splitCitations(m.content).map((seg, i) => seg.kind === "text" ? <span key={i}>{seg.text}</span> : (
              <span key={i}>{seg.ranks.filter((r) => valid.has(r)).map((r) => (
                <button key={r} onClick={() => onOpenSource(m, r)} className="mx-0.5 rounded bg-brand-100 px-1.5 text-xs font-medium text-brand-700 hover:bg-brand-500 hover:text-white" aria-label={`${t.sources} ${r}`}>S{r}</button>
              ))}</span>
            ))}
          </p>
        )}
        {!isUser && (
          <div className="mt-2 flex items-center gap-2 border-t pt-2 text-xs text-slate-500">
            {m.sources.length > 0 && <button className="underline" onClick={() => onOpenSource(m, m.sources.find((s) => s.cited)?.rank ?? 1)}>{t.sources} ({m.sources.length})</button>}
            <span className="flex-1" />
            {voted ? <span>{t.thanks}</span> : (<>
              <button onClick={() => vote(1)} aria-label={t.helpful} className="rounded px-2 py-1 hover:bg-slate-100">👍</button>
              <button onClick={() => vote(-1)} aria-label={t.notHelpful} className="rounded px-2 py-1 hover:bg-slate-100">👎</button>
            </>)}
          </div>
        )}
      </div>
    </div>
  );
}
