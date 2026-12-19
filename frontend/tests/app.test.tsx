import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../src/App";
import type { AskResponse } from "../src/types";
import { t } from "../src/utils/i18n";

afterEach(() => vi.restoreAllMocks());

const reply: AskResponse = {
  status: "answered", answer: "عاصمة مصر هي القاهرة [S1].", meta: { cached: false, latency_ms: 800, trace_id: "x1", model: "m", grounding_score: 1, pii_masked: [] },
  sources: [{ rank: 1, passage_id: "p1", title: "القاهرة", text: "القاهرة عاصمة مصر", score: 0.9, cited: true, source_url: "https://example.test/1", source_category: "wikipedia" }],
};
function route(handler: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (u, init) => handler(String(u), init));
}
const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status });

describe("App", () => {
  it("renders the hero, loads examples, asks a question and shows the cited answer", async () => {
    const f = route((u) => u.endsWith("/examples") ? json({ examples: ["ما عاصمة مصر؟"] }) : json(reply));
    render(<App />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(t.headline);
    expect(await screen.findByRole("button", { name: "ما عاصمة مصر؟" })).toBeInTheDocument();
    await userEvent.type(screen.getByRole("textbox"), "ما عاصمة مصر؟{Enter}");
    expect(await screen.findByText("إجابة موثّقة بالمصادر")).toBeInTheDocument();
    expect(screen.getByLabelText(`${t.sources} 1`)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "https://example.test/1" })).toHaveAttribute("rel", "noopener noreferrer");
    const post = f.mock.calls.find((c) => String(c[0]).endsWith("/ask"))!;
    expect(JSON.parse(post[1]!.body as string)).toEqual({ question: "ما عاصمة مصر؟" });      // contract: only {question}
  });
  it("picking an example asks it immediately", async () => {
    const f = route((u) => u.endsWith("/examples") ? json({ examples: ["سؤال مثال"] }) : json(reply));
    render(<App />);
    await userEvent.click(await screen.findByRole("button", { name: "سؤال مثال" }));
    await waitFor(() => expect(f.mock.calls.some((c) => String(c[0]).endsWith("/ask"))).toBe(true));
    expect(await screen.findByLabelText(`${t.sources} 1`)).toBeInTheDocument();
  });
  it("shows a safe Arabic message for rate limiting and server errors, never raw codes", async () => {
    let status = 429;
    route((u) => u.endsWith("/examples") ? json({ examples: [] }) : json({ error: { code: "rate_limited", message: "secret" } }, status));
    render(<App />);
    await userEvent.type(screen.getByRole("textbox"), "س{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent(t.rateLimited);
    status = 500; await userEvent.type(screen.getByRole("textbox"), "{Enter}");
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(t.error));
    expect(screen.getByRole("alert")).not.toHaveTextContent("secret");
  });
  it("network failure gets its own message", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("down"));
    render(<App />);
    await userEvent.type(screen.getByRole("textbox"), "س{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent(t.network);
  });
  it("navigates between pages by hash and back home", async () => {
    route(() => json({ examples: [] }));
    render(<App />);
    await userEvent.click(screen.getByRole("link", { name: "الميزات" }));
    expect(await screen.findByRole("heading", { level: 1, name: "الميزات" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("link", { name: t.back }));
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(t.headline);
  });
  it("dark mode toggles the html class and persists the choice", async () => {
    route(() => json({ examples: [] }));
    render(<App />);
    await userEvent.click(screen.getByRole("switch", { name: t.darkMode }));
    expect(document.documentElement).toHaveClass("dark"); expect(localStorage.getItem("dalil-theme")).toBe("dark");
    await userEvent.click(screen.getByRole("switch", { name: t.darkMode }));
    expect(document.documentElement).not.toHaveClass("dark"); expect(localStorage.getItem("dalil-theme")).toBe("light");
  });
});
