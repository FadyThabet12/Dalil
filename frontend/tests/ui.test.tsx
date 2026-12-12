import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";
import { MessageBubble } from "../src/features/chat/MessageBubble";
import { Sidebar } from "../src/features/conversations/Sidebar";
import { SourcePanel } from "../src/features/sources/SourcePanel";
import type { Message, Source } from "../src/types/api";
import { t } from "../src/utils/i18n";
import { validEmail } from "../src/features/auth/AuthPages";

const src = (rank: number, cited: boolean): Source => ({ passage_id: `p_${rank}`, rank, score: 0.5, cited, text: `نص ${rank}`, title: null, metadata: {} });
const msg: Message = { id: 1, role: "assistant", content: "جواب [S1] [S9]", insufficient_evidence: false, sources: [src(1, true), src(2, false)], created_at: "" };

describe("UI", () => {
  it("renders only citation chips that map to real sources and opens the panel", async () => {
    const open = vi.fn(); render(<MessageBubble m={msg} onOpenSource={open} />);
    expect(screen.queryByLabelText(`${t.sources} 9`)).toBeNull();
    await userEvent.click(screen.getByLabelText(`${t.sources} 1`)); expect(open).toHaveBeenCalledWith(msg, 1);
  });
  it("source panel shows passage id and cited state", () => {
    const qc = new QueryClient(); render(<QueryClientProvider client={qc}><SourcePanel sources={msg.sources} selectedRank={1} onSelect={() => {}} onClose={() => {}} /></QueryClientProvider>);
    expect(screen.getByText("p_1")).toBeInTheDocument(); expect(screen.getByText(t.cited)).toBeInTheDocument();
  });
  it("asks for confirmation before deleting", async () => {
    const del = vi.fn(); render(<Sidebar items={[{ id: 3, title: "س", created_at: "2026-01-01", updated_at: "2026-01-01" }]} activeId={null} onSelect={() => {}} onNew={() => {}} onDelete={del} />);
    await userEvent.click(screen.getByLabelText(/س/, { selector: "button[aria-label^='" + t.delete + "']" }));
    expect(del).not.toHaveBeenCalled(); await userEvent.click(screen.getByRole("button", { name: t.delete })); expect(del).toHaveBeenCalledWith(3);
  });
  it("is RTL at the document root and has no upload controls", async () => {
    const html = (await import("node:fs")).readFileSync("index.html", "utf8");
    expect(html).toContain('dir="rtl"'); expect(html).toContain('lang="ar"');
    expect(document.querySelector('input[type="file"]')).toBeNull();
  });
  it("validates emails", () => { expect(validEmail("a@b.co")).toBe(true); expect(validEmail("a@b")).toBe(false); });
});
