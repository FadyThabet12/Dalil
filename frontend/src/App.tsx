import { useEffect, useRef, useState } from "react";
import { AnswerCard } from "./components/AnswerCard";
import { ExampleChips } from "./components/ExampleChips";
import { Header } from "./components/Header";
import { Logo } from "./components/Logo";
import { ModeChips } from "./components/ModeChips";
import { QuestionBox } from "./components/QuestionBox";
import { useRoute } from "./hooks/useRoute";
import { useTheme } from "./hooks/useTheme";
import { About, Features, Sources } from "./pages/Pages";
import { api, errorText } from "./services/api";
import type { AskResponse, ViewMode } from "./types";
import { t } from "./utils/i18n";

export default function App() {
  const route = useRoute();
  const [dark, toggleTheme] = useTheme();
  const [res, setRes] = useState<AskResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [examples, setExamples] = useState<string[]>([]);
  const [mode, setMode] = useState<ViewMode>("verified");
  const [seed, setSeed] = useState({ q: "", n: 0 });     // changing n remounts the box with a picked example
  const top = useRef<HTMLDivElement>(null);

  useEffect(() => { api.examples().then(setExamples); }, []);

  async function ask(q: string) {
    setBusy(true); setError("");
    try { setRes(await api.ask(q)); setTimeout(() => top.current?.scrollIntoView?.({ behavior: "smooth" }), 50); }
    catch (e) { setRes(null); setError(errorText(e, t)); }
    finally { setBusy(false); }
  }

  return (
    <div className="flex min-h-screen flex-col">
      <div className="ambient" aria-hidden><i className="a" /><i className="b" /><i className="c" /><i className="d" /></div>
      <Header route={route} dark={dark} onToggleTheme={toggleTheme} />
      <main className="flex-1">
        {route === "about" && <About />}
        {route === "sources" && <Sources />}
        {route === "features" && <Features />}
        {route === "home" && (
          <div className="mx-auto flex w-full max-w-3xl flex-col items-center gap-5 px-4 pb-14 pt-6 text-center sm:pt-8">
            <Logo />
            <p className="pill rounded-full px-4 py-1 text-xs text-muted">{t.badge}</p>
            <div className="space-y-2">
              <h1 className="text-2xl font-bold leading-snug sm:text-[2.1rem]">{t.headline}</h1>
              <p className="text-muted">{t.subtitle}</p>
            </div>

            <div className="w-full text-start">
              <QuestionBox key={seed.n} initial={seed.q} onAsk={ask} busy={busy} footer={<ModeChips value={mode} onChange={setMode} />} />
            </div>
            <ExampleChips items={examples} disabled={busy} onPick={(q) => { setSeed({ q, n: seed.n + 1 }); ask(q); }} />

            <div ref={top} className="w-full space-y-4">
              {busy && (
                <div role="status" aria-live="polite" className="glass animate-pulse space-y-3 rounded-3xl p-6 text-start">
                  <div className="h-4 w-1/3 rounded bg-[var(--blue-soft)]" /><div className="h-4 w-full rounded bg-[var(--teal-soft)]" /><div className="h-4 w-4/5 rounded bg-[var(--gold-soft)]" />
                  <p className="text-sm text-muted">{t.asking}</p>
                </div>
              )}
              {error && <div role="alert" className="rounded-2xl border border-[var(--danger)] bg-[var(--danger-soft)] px-4 py-3 text-start text-[var(--danger)]">{error}</div>}
              {res && !busy && <AnswerCard key={res.meta.trace_id ?? res.answer} res={res} mode={mode} onFeedback={(r) => { api.feedback(r, res.status).catch(() => undefined); }} />}
            </div>
          </div>
        )}
      </main>
      <footer className="border-t border-line bg-[var(--surface)] px-4 py-3 text-center text-xs text-muted backdrop-blur-md">{t.footer}</footer>
    </div>
  );
}
