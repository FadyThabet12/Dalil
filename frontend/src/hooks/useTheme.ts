import { useCallback, useEffect, useState } from "react";

const KEY = "dalil-theme";
const initial = (): boolean => {
  if (typeof document !== "undefined" && document.documentElement.classList.contains("dark")) return true;   // set by /theme-init.js
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) return saved === "dark";
  } catch { /* storage blocked */ }
  return typeof window !== "undefined" && !!window.matchMedia?.("(prefers-color-scheme: dark)").matches;
};

export function useTheme(): [boolean, () => void] {
  const [dark, setDark] = useState(initial);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    try { localStorage.setItem(KEY, dark ? "dark" : "light"); } catch { /* storage blocked */ }
  }, [dark]);
  return [dark, useCallback(() => setDark((d) => !d), [])];
}
