import { useId } from "react";
import { t } from "../utils/i18n";

/** Compass-in-orbit mark + wordmark. Text is real text (not an image) so it stays crisp, translatable and selectable. */
export function Logo({ compact = false }: { compact?: boolean }) {
  const id = useId().replace(/:/g, "");
  const size = compact ? 56 : 104;
  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size} viewBox="0 0 120 120" role="img" aria-label="Dalil" className="overflow-visible">
        <defs>
          <linearGradient id={`${id}b`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#38bdf8" /><stop offset="1" stopColor="#1d4ed8" /></linearGradient>
          <linearGradient id={`${id}g`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fde68a" /><stop offset="1" stopColor="#f2b84b" /></linearGradient>
          <linearGradient id={`${id}t`} x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#5eead4" /><stop offset="1" stopColor="#38bdf8" /></linearGradient>
        </defs>
        <g className="orbit-spin">
          <ellipse cx="60" cy="60" rx="52" ry="19" transform="rotate(-24 60 60)" fill="none" stroke={`url(#${id}t)`} strokeWidth="2.6" opacity=".85" />
          <ellipse cx="60" cy="60" rx="52" ry="19" transform="rotate(24 60 60)" fill="none" stroke={`url(#${id}g)`} strokeWidth="2.2" opacity=".8" />
          <circle cx="104" cy="44" r="3.4" fill="#f2b84b" /><circle cx="16" cy="76" r="3" fill="#2dd4bf" />
        </g>
        <circle cx="60" cy="60" r="29" fill="rgba(255,255,255,.55)" stroke={`url(#${id}t)`} strokeWidth="2" />
        <g transform="rotate(38 60 60)">
          <polygon points="60,28 68,60 60,92 52,60" fill={`url(#${id}b)`} />
          <polygon points="60,28 68,60 60,60" fill="#7dd3fc" opacity=".85" />
          <polygon points="28,60 60,52 92,60 60,68" fill={`url(#${id}g)`} opacity=".92" />
        </g>
        <circle cx="60" cy="60" r="5.5" fill="#fff" stroke="#1d4ed8" strokeWidth="2.5" />
        <path d="M22 18l1.8 4.6 4.6 1.8-4.6 1.8L22 31l-1.8-4.8-4.6-1.8 4.6-1.8z" fill="#38bdf8" opacity=".9" />
      </svg>
      <div className={`wordmark ${compact ? "text-4xl" : "-mt-1 text-5xl sm:text-[3.4rem]"}`}>{t.title}</div>
      <div dir="ltr" className="mt-1 text-xs font-semibold tracking-[0.55em] text-muted">DALIL</div>
    </div>
  );
}
