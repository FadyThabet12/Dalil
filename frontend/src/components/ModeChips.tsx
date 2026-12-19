import type { ViewMode } from "../types";
import { modes, t } from "../utils/i18n";
import { Bars, Lines, Search } from "./Icons";

const ICON = { verified: Search, analysis: Bars, summary: Lines };
const TONE: Record<ViewMode, string> = { verified: "var(--teal)", analysis: "var(--blue)", summary: "var(--gold)" };

export function ModeChips({ value, onChange }: { value: ViewMode; onChange: (m: ViewMode) => void }) {
  return (
    <div role="group" aria-label={t.viewMode} className="flex flex-wrap gap-2">
      {modes.map((m) => {
        const Icon = ICON[m.id]; const on = value === m.id;
        return (
          <button key={m.id} type="button" aria-pressed={on} title={m.hint} onClick={() => onChange(m.id)}
            style={{ color: TONE[m.id], borderColor: on ? TONE[m.id] : undefined }}
            className={`pill inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-[0.8rem] font-medium transition ${on ? "bg-[var(--surface-solid)] shadow-sm" : "opacity-80 hover:opacity-100"}`}>
            {m.label}<Icon width={14} height={14} />
          </button>
        );
      })}
    </div>
  );
}
