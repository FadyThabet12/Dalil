import type { Route } from "../types";
import { href } from "../hooks/useRoute";
import { nav, t } from "../utils/i18n";
import { Moon, Sun } from "./Icons";

export function Header({ route, dark, onToggleTheme }: { route: Route; dark: boolean; onToggleTheme: () => void }) {
  return (
    <header className="sticky top-0 z-20 border-b border-line bg-[var(--surface)] backdrop-blur-md">
      <div className="mx-auto flex min-h-14 max-w-6xl flex-wrap items-center justify-between gap-x-4 gap-y-1 px-4 py-1 sm:px-8">
        <nav aria-label={t.mainNav}>
          <ul className="flex flex-wrap items-center gap-x-4 text-[0.82rem] sm:gap-x-8 sm:text-[0.95rem]">
            {nav.map((n) => (
              <li key={n.route}>
                <a className="nav-link whitespace-nowrap py-2" href={href(n.route)} aria-current={route === n.route ? "page" : undefined}>{n.label}</a>
              </li>
            ))}
          </ul>
        </nav>
        <button type="button" role="switch" aria-checked={dark} aria-label={t.darkMode} onClick={onToggleTheme}
          className="pill relative flex h-7 w-[3.25rem] shrink-0 items-center rounded-full px-1 transition-colors">
          <span aria-hidden className={`flex h-5 w-5 items-center justify-center rounded-full bg-[var(--surface-solid)] text-brand shadow transition-transform duration-200 ${dark ? "-translate-x-[1.5rem]" : "translate-x-0"}`}>
            {dark ? <Moon width={13} height={13} /> : <Sun width={13} height={13} />}
          </span>
        </button>
      </div>
    </header>
  );
}
