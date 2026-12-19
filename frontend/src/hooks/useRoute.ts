import { useEffect, useState } from "react";
import type { Route } from "../types";

const ROUTES: Route[] = ["home", "about", "sources", "features"];
export const parseRoute = (hash: string): Route => {
  const r = hash.replace(/^#\/?/, "") as Route;
  return ROUTES.includes(r) ? r : "home";
};
export const href = (r: Route) => (r === "home" ? "#/" : `#/${r}`);

/** Tiny hash router: no dependency, works behind nginx `try_files` without server-side route config. */
export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseRoute(window.location.hash));
  useEffect(() => {
    const on = () => { setRoute(parseRoute(window.location.hash)); window.scrollTo?.(0, 0); };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}
