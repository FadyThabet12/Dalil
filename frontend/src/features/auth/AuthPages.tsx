import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button, ErrorBanner, Field } from "../../components/ui";
import { errorText } from "../../services/api";
import { t } from "../../utils/i18n";
import { useAuth } from "./AuthContext";

export const validEmail = (v: string) => /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(v);

function Shell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <main className="flex min-h-full items-center justify-center bg-gradient-to-br from-brand-50 to-white p-4">
      <div className="w-full max-w-md space-y-6 rounded-2xl bg-white p-8 shadow-lg">
        <div className="space-y-1 text-center"><h1 className="text-xl font-bold text-brand-700">{t.appName}</h1><p className="text-slate-600">{title}</p></div>
        {children}
        <p className="text-center text-xs text-slate-500">{t.fixedDataset}</p>
      </div>
    </main>
  );
}

export function LoginPage() {
  const { login } = useAuth(); const nav = useNavigate();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [errs, setErrs] = useState<Record<string, string>>({}); const [apiErr, setApiErr] = useState(""); const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault(); setApiErr("");
    const v: Record<string, string> = {};
    if (!validEmail(email)) v.email = t.invalidEmail;
    if (!password) v.password = t.required;
    setErrs(v); if (Object.keys(v).length) return;
    setBusy(true);
    try { await login(email, password); nav("/"); } catch (x) { setApiErr(errorText(x, t)); } finally { setBusy(false); }
  }
  return (
    <Shell title={t.login}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {apiErr && <ErrorBanner>{apiErr}</ErrorBanner>}
        <Field label={t.email} name="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} error={errs.email} dir="ltr" />
        <Field label={t.password} name="password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} error={errs.password} dir="ltr" />
        <Button type="submit" disabled={busy} className="w-full">{t.login}</Button>
      </form>
      <p className="text-center text-sm">{t.noAccount} <Link className="text-brand-600 underline" to="/register">{t.register}</Link></p>
    </Shell>
  );
}

export function RegisterPage() {
  const { register } = useAuth(); const nav = useNavigate();
  const [f, setF] = useState({ email: "", name: "", password: "" });
  const [errs, setErrs] = useState<Record<string, string>>({}); const [apiErr, setApiErr] = useState(""); const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault(); setApiErr("");
    const v: Record<string, string> = {};
    if (!f.name.trim()) v.name = t.required;
    if (!validEmail(f.email)) v.email = t.invalidEmail;
    if (f.password.length < 8) v.password = t.passwordMin;
    setErrs(v); if (Object.keys(v).length) return;
    setBusy(true);
    try { await register(f.email, f.name, f.password); nav("/"); } catch (x) { setApiErr(errorText(x, t)); } finally { setBusy(false); }
  }
  return (
    <Shell title={t.register}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {apiErr && <ErrorBanner>{apiErr}</ErrorBanner>}
        <Field label={t.fullName} name="name" autoComplete="name" value={f.name} onChange={set("name")} error={errs.name} />
        <Field label={t.email} name="email" type="email" autoComplete="email" value={f.email} onChange={set("email")} error={errs.email} dir="ltr" />
        <Field label={t.password} name="password" type="password" autoComplete="new-password" value={f.password} onChange={set("password")} error={errs.password} dir="ltr" />
        <Button type="submit" disabled={busy} className="w-full">{t.register}</Button>
      </form>
      <p className="text-center text-sm">{t.haveAccount} <Link className="text-brand-600 underline" to="/login">{t.login}</Link></p>
    </Shell>
  );
}
