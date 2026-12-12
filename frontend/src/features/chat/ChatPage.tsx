import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, errorText } from "../../services/api";
import type { Message, Source } from "../../types/api";
import { t } from "../../utils/i18n";
import { Button, ErrorBanner, Spinner } from "../../components/ui";
import { useAuth } from "../auth/AuthContext";
import { Sidebar } from "../conversations/Sidebar";
import { SourcePanel } from "../sources/SourcePanel";
import { MessageBubble } from "./MessageBubble";

export function ChatPage() {
  const { id } = useParams(); const activeId = id ? Number(id) : null;
  const nav = useNavigate(); const qc = useQueryClient(); const { user, logout } = useAuth();
  const [draft, setDraft] = useState(""); const [pending, setPending] = useState<string | null>(null);
  const [panel, setPanel] = useState<{ sources: Source[]; rank: number } | null>(null);
  const [navOpen, setNavOpen] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  const list = useQuery({ queryKey: ["conversations"], queryFn: api.conversations });
  const detail = useQuery({ queryKey: ["conversation", activeId], queryFn: () => api.conversation(activeId!), enabled: activeId !== null, retry: false });
  const ask = useMutation({
    mutationFn: (q: string) => api.ask(q, activeId ?? undefined),
    onMutate: (q) => setPending(q),
    onSuccess: (r) => {
      setDraft(""); qc.invalidateQueries({ queryKey: ["conversations"] });
      qc.invalidateQueries({ queryKey: ["conversation", r.conversation_id] });
      if (activeId !== r.conversation_id) nav(`/c/${r.conversation_id}`);
      setPanel(null);
    },
    onSettled: () => setPending(null),
  });
  const del = useMutation({
    mutationFn: api.deleteConversation,
    onSuccess: (_d, deleted) => { qc.invalidateQueries({ queryKey: ["conversations"] }); if (deleted === activeId) nav("/"); },
  });

  const messages: Message[] = activeId ? detail.data?.messages ?? [] : [];
  useEffect(() => { bottom.current?.scrollIntoView?.({ behavior: "smooth" }); }, [messages.length, pending]);

  function submit(e: FormEvent) { e.preventDefault(); const q = draft.trim(); if (q && !ask.isPending) ask.mutate(q); }

  return (
    <div className="flex h-full">
      <div className={`${navOpen ? "fixed inset-0 z-20 block" : "hidden"} md:static md:block`}>
        <Sidebar items={list.data ?? []} activeId={activeId} onNew={() => { nav("/"); setNavOpen(false); setPanel(null); }}
          onSelect={(i) => { nav(`/c/${i}`); setNavOpen(false); setPanel(null); }} onDelete={(i) => del.mutate(i)} />
      </div>
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b bg-white px-4 py-3">
          <button className="md:hidden" aria-label={t.history} onClick={() => setNavOpen(!navOpen)}>☰</button>
          <h1 className="flex-1 truncate font-semibold text-brand-700">{t.appName}</h1>
          {user?.role === "admin" && <Link to="/admin" className="text-sm text-brand-600 underline">{t.admin}</Link>}
          <span className="hidden text-sm text-slate-500 sm:inline" dir="ltr">{user?.email}</span>
          <Button variant="ghost" onClick={logout}>{t.logout}</Button>
        </header>

        <div className="flex min-h-0 flex-1">
          <section className="flex min-w-0 flex-1 flex-col" aria-live="polite">
            <div className="flex-1 space-y-4 overflow-y-auto p-4">
              {!activeId && !pending && <div className="mx-auto mt-16 max-w-md space-y-2 text-center text-slate-500"><p>{t.empty}</p><p className="text-xs">{t.fixedDataset}</p></div>}
              {detail.isLoading && <Spinner />}
              {detail.isError && <ErrorBanner>{errorText(detail.error, t)}</ErrorBanner>}
              {messages.map((m) => <MessageBubble key={m.id} m={m} onOpenSource={(msg, rank) => setPanel({ sources: msg.sources, rank })} />)}
              {pending && (<>
                <div className="flex justify-start"><div className="max-w-[85%] rounded-2xl bg-brand-600 px-4 py-3 text-sm text-white">{pending}</div></div>
                <Spinner label={t.thinking} />
              </>)}
              {ask.isError && <ErrorBanner>{errorText(ask.error, t)}</ErrorBanner>}
              <div ref={bottom} />
            </div>
            <form onSubmit={submit} className="border-t bg-white p-3">
              <div className="flex gap-2">
                <textarea value={draft} onChange={(e) => setDraft(e.target.value)} rows={2} maxLength={1000} aria-label={t.askPlaceholder} placeholder={t.askPlaceholder}
                  onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(e as unknown as FormEvent); } }}
                  className="flex-1 resize-none rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100" />
                <Button type="submit" disabled={!draft.trim() || ask.isPending}>{t.send}</Button>
              </div>
              <p className="mt-2 text-center text-xs text-slate-400">{t.fixedDataset}</p>
            </form>
          </section>
          {panel && <div className="fixed inset-0 z-30 bg-white md:static md:inset-auto md:z-auto"><SourcePanel sources={panel.sources} selectedRank={panel.rank} onSelect={(rank) => setPanel({ ...panel, rank })} onClose={() => setPanel(null)} /></div>}
        </div>
      </main>
    </div>
  );
}
