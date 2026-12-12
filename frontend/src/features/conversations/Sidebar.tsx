import { useState } from "react";
import type { Conversation } from "../../types/api";
import { t } from "../../utils/i18n";
import { Button } from "../../components/ui";

export const fmt = (iso: string) => new Date(iso).toLocaleString("ar-EG", { dateStyle: "short", timeStyle: "short" });

export function Sidebar({ items, activeId, onSelect, onNew, onDelete }: {
  items: Conversation[]; activeId: number | null; onSelect: (id: number) => void; onNew: () => void; onDelete: (id: number) => void;
}) {
  const [confirmId, setConfirmId] = useState<number | null>(null);
  return (
    <nav aria-label={t.history} className="flex h-full w-full flex-col gap-2 bg-slate-900 p-3 text-slate-100 md:w-72">
      <Button onClick={onNew} className="w-full">＋ {t.newChat}</Button>
      <ul className="flex-1 space-y-1 overflow-y-auto">
        {items.map((c) => (
          <li key={c.id} className={`group rounded-xl px-3 py-2 ${c.id === activeId ? "bg-slate-700" : "hover:bg-slate-800"}`}>
            {confirmId === c.id ? (
              <div role="alertdialog" aria-label={t.deleteConfirm} className="space-y-2 text-xs">
                <p>{t.deleteConfirm}</p>
                <div className="flex gap-2">
                  <Button variant="danger" className="!px-2 !py-1 text-xs" onClick={() => { onDelete(c.id); setConfirmId(null); }}>{t.delete}</Button>
                  <Button variant="ghost" className="!px-2 !py-1 text-xs !text-slate-200" onClick={() => setConfirmId(null)}>{t.cancel}</Button>
                </div>
              </div>
            ) : (
              <div className="flex items-start gap-2">
                <button className="flex-1 text-start" onClick={() => onSelect(c.id)}>
                  <span className="block truncate text-sm">{c.title}</span>
                  <span className="block text-xs text-slate-400">{fmt(c.updated_at)}</span>
                </button>
                <button aria-label={`${t.delete}: ${c.title}`} onClick={() => setConfirmId(c.id)} className="rounded p-1 text-slate-400 opacity-0 hover:text-red-400 focus:opacity-100 group-hover:opacity-100">🗑</button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </nav>
  );
}
