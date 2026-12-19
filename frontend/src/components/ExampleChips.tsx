import { t } from "../utils/i18n";

export function ExampleChips({ items, onPick, disabled }: { items: string[]; onPick: (q: string) => void; disabled: boolean }) {
  if (items.length === 0) return null;
  return (
    <section aria-label={t.examples} className="space-y-2.5">
      <p className="text-center text-sm text-muted">{t.examples}</p>
      <ul className="flex flex-wrap justify-center gap-2">
        {items.map((q) => (
          <li key={q} className="max-w-full">
            <button type="button" disabled={disabled} onClick={() => onPick(q)} title={q}
              className="pill max-w-full truncate rounded-full px-4 py-2 text-sm transition hover:border-[var(--line-strong)] hover:text-brand disabled:opacity-50">{q}</button>
          </li>
        ))}
      </ul>
    </section>
  );
}
