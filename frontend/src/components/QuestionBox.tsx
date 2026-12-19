import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { t } from "../utils/i18n";
import { Mic, Sparkle } from "./Icons";

const MAX = 1000;

interface Recognition { lang: string; interimResults: boolean; onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null; onend: (() => void) | null; onerror: (() => void) | null; start(): void; stop(): void }
type RecognitionCtor = new () => Recognition;
const speechCtor = (): RecognitionCtor | null => {
  const w = window as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
};

export function QuestionBox({ onAsk, busy, initial = "", footer }: { onAsk: (q: string) => void; busy: boolean; initial?: string; footer?: ReactNode }) {
  const [text, setText] = useState(initial);
  const [listening, setListening] = useState(false);
  const ref = useRef<HTMLTextAreaElement>(null);
  const rec = useRef<Recognition | null>(null);
  const canSpeak = typeof window !== "undefined" && speechCtor() !== null;
  const q = text.trim();
  const submit = (e?: FormEvent) => { e?.preventDefault(); if (q && !busy) onAsk(q); };

  useEffect(() => {                                   // grow with content, up to ~5 lines
    const el = ref.current; if (!el) return;
    el.style.height = "auto"; el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
  }, [text]);
  useEffect(() => () => rec.current?.stop(), []);

  function toggleMic() {
    if (listening) { rec.current?.stop(); return; }
    const C = speechCtor(); if (!C) return;
    const r = new C(); r.lang = "ar-SA"; r.interimResults = false;
    r.onresult = (e) => {
      const said = Array.from(e.results).map((x) => x[0].transcript).join(" ").trim();
      if (said) setText((prev) => `${prev}${prev && !/\s$/.test(prev) ? " " : ""}${said}`.slice(0, MAX));
    };
    r.onend = () => setListening(false); r.onerror = () => setListening(false);
    rec.current = r; setListening(true);
    try { r.start(); } catch { setListening(false); }
  }

  return (
    <form onSubmit={submit} className="ask-box rounded-[1.4rem] p-3 sm:p-4">
      <div className="flex items-center gap-3 sm:gap-4">
        <div className="flex min-w-0 flex-1 items-center gap-1 rounded-xl border border-line bg-[var(--surface-solid)] pe-2 focus-within:border-[var(--blue-2)]">
          <textarea ref={ref} value={text} rows={1} maxLength={MAX} aria-label={t.placeholder} placeholder={t.placeholder}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); } }}
            className="min-h-[2.75rem] min-w-0 flex-1 resize-none bg-transparent px-4 py-2.5 text-[1.05rem] leading-7 text-ink placeholder:text-muted focus:outline-none" />
          {canSpeak && (
            <button type="button" onClick={toggleMic} aria-pressed={listening} aria-label={listening ? t.micStop : t.mic} title={t.micHint}
              className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full transition ${listening ? "bg-[var(--danger-soft)] text-[var(--danger)]" : "text-muted hover:text-ink"}`}>
              <Mic />
            </button>
          )}
        </div>
        <SubmitButton disabled={!q || busy} busy={busy} />
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-x-4 gap-y-2 px-0.5">
        <div>{footer}</div>
        <span dir="ltr" className="text-xs tabular-nums text-muted">{text.length} / {MAX}</span>
      </div>
    </form>
  );
}

function SubmitButton({ disabled, busy }: { disabled: boolean; busy: boolean }) {
  return (
    <button type="submit" disabled={disabled} className="btn-ask halo relative flex h-11 items-center gap-2 rounded-xl px-5 font-bold transition">
      {busy ? t.asking : <>{t.ask}<Sparkle width={16} height={16} /></>}
    </button>
  );
}
