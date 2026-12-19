import "@testing-library/jest-dom/vitest";
import { afterEach } from "vitest";

window.scrollTo = () => undefined;                      // jsdom: "not implemented"
Element.prototype.scrollIntoView = () => undefined;
afterEach(() => { document.documentElement.classList.remove("dark"); try { localStorage.clear(); } catch { /* ignore */ } window.location.hash = ""; });
