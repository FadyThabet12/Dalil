import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import html from "../index.html?raw";
import { AnswerCard } from "../src/components/AnswerCard";
import { Header } from "../src/components/Header";
import { ModeChips } from "../src/components/ModeChips";
import { QuestionBox } from "../src/components/QuestionBox";
import { parseRoute } from "../src/hooks/useRoute";
import type { AskResponse, Source } from "../src/types";
import { statusInfo, t } from "../src/utils/i18n";

const src = (rank: number, cited: boolean, text = `نص ${rank}`): Source => ({ rank, passage_id: `p_${rank}`, title: null, text, score: 0.5, cited, source_url: null, source_category: null });
const meta = { cached: false, latency_ms: 1200, trace_id: "t", model: "m", grounding_score: 1, pii_masked: [] };
const answered: AskResponse = { status: "answered", answer: "جواب [S1] [S9]", sources: [src(1, true), src(2, false)], meta };

describe("QuestionBox", () => {
  it("submits trimmed text on click and Enter; disabled when empty or busy", async () => {
    const ask = vi.fn(); const { rerender } = render(<QuestionBox onAsk={ask} busy={false} />);
    const btn = screen.getByRole("button", { name: new RegExp(t.ask) }); expect(btn).toBeDisabled();
    await userEvent.type(screen.getByRole("textbox"), "  ما هذا؟  "); await userEvent.click(btn);
    expect(ask).toHaveBeenCalledWith("ما هذا؟");
    await userEvent.type(screen.getByRole("textbox"), "{Enter}"); expect(ask).toHaveBeenCalledTimes(2);
    rerender(<QuestionBox onAsk={ask} busy />); expect(screen.getByRole("button", { name: new RegExp(t.asking) })).toBeDisabled();
  });
  it("Shift+Enter does not submit and the counter tracks length", async () => {
    const ask = vi.fn(); render(<QuestionBox onAsk={ask} busy={false} />);
    await userEvent.type(screen.getByRole("textbox"), "سؤال{Shift>}{Enter}{/Shift}"); expect(ask).not.toHaveBeenCalled();
    expect(screen.getByText(/\/ 1000/)).toHaveTextContent("5 / 1000");
  });
  it("caps input at 1000 characters (the API limit)", () => {
    render(<QuestionBox onAsk={() => {}} busy={false} />); expect(screen.getByRole("textbox")).toHaveAttribute("maxlength", "1000");
  });
  it("hides the microphone when the browser has no speech recognition", () => {
    render(<QuestionBox onAsk={() => {}} busy={false} />); expect(screen.queryByRole("button", { name: t.mic })).toBeNull();
  });
  it("dictation appends the transcript when speech recognition exists", async () => {
    let inst: { onresult: (e: unknown) => void; onend: () => void } | undefined;
    class FakeRec { lang = ""; interimResults = false; onresult: ((e: unknown) => void) | null = null; onend: (() => void) | null = null; onerror = null;
      constructor() { inst = this as never; } start() {} stop() { this.onend?.(); } }
    (window as unknown as Record<string, unknown>).webkitSpeechRecognition = FakeRec;
    try {
      render(<QuestionBox onAsk={() => {}} busy={false} />);
      await userEvent.click(screen.getByRole("button", { name: t.mic }));
      expect(screen.getByRole("button", { name: t.micStop })).toHaveAttribute("aria-pressed", "true");
      const { act } = await import("@testing-library/react");
      act(() => inst!.onresult({ results: [[{ transcript: "ما عاصمة مصر" }]] }));
      expect(screen.getByRole("textbox")).toHaveValue("ما عاصمة مصر");
    } finally { delete (window as unknown as Record<string, unknown>).webkitSpeechRecognition; }
  });
});

describe("AnswerCard", () => {
  it("shows status label, only valid citation chips, and sources", () => {
    render(<AnswerCard res={answered} onFeedback={() => {}} />);
    expect(screen.getByText(statusInfo.answered.label)).toBeInTheDocument();
    expect(screen.queryByLabelText(`${t.sources} 9`)).toBeNull(); expect(screen.getByLabelText(`${t.sources} 1`)).toBeInTheDocument();
    expect(screen.getByText("نص 1")).toBeInTheDocument(); expect(screen.getByText(t.cited)).toBeInTheDocument();
  });
  it("out-of-scope answer shows the refusal, a distinct label and NO sources", () => {
    const res: AskResponse = { status: "out_of_scope", answer: "عذرًا، هذا السؤال خارج نطاق البيانات التي أملكها.", sources: [], meta };
    render(<AnswerCard res={res} onFeedback={() => {}} />);
    expect(screen.getByText(statusInfo.out_of_scope.label)).toBeInTheDocument(); expect(screen.getByText(/خارج نطاق البيانات التي أملكها/)).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: t.sources })).toBeNull();
  });
  it("sends feedback once", async () => {
    const fb = vi.fn(); render(<AnswerCard res={answered} onFeedback={fb} />);
    await userEvent.click(screen.getByLabelText(t.helpful)); expect(fb).toHaveBeenCalledWith("up"); expect(screen.getByText(t.thanks)).toBeInTheDocument();
    expect(screen.queryByLabelText(t.helpful)).toBeNull();
  });
  it("summary mode hides sources until asked; a citation chip opens them", async () => {
    render(<AnswerCard res={answered} onFeedback={() => {}} mode="summary" />);
    expect(screen.queryByText("نص 1")).toBeNull();
    await userEvent.click(screen.getByLabelText(`${t.sources} 1`)); expect(screen.getByText("نص 1")).toBeInTheDocument();
  });
  it("analysis mode expands long passages fully", () => {
    const long = "ك".repeat(500); const res = { ...answered, sources: [src(1, true, long)] };
    const { rerender } = render(<AnswerCard res={res} onFeedback={() => {}} mode="verified" />);
    expect(screen.queryByText(long)).toBeNull();                       // truncated preview in normal mode
    rerender(<AnswerCard res={res} onFeedback={() => {}} mode="analysis" />); expect(screen.getByText(long)).toBeInTheDocument();
  });
});

describe("ModeChips", () => {
  it("is a pressed-state group and reports changes", async () => {
    const on = vi.fn(); render(<ModeChips value="verified" onChange={on} />);
    const g = screen.getByRole("group", { name: t.viewMode });
    expect(within(g).getByRole("button", { name: /بحث موثق/ })).toHaveAttribute("aria-pressed", "true");
    await userEvent.click(within(g).getByRole("button", { name: /ملخص سريع/ })); expect(on).toHaveBeenCalledWith("summary");
  });
});

describe("Header / theme", () => {
  it("marks the active route and toggles dark mode via a switch", async () => {
    const toggle = vi.fn(); render(<Header route="about" dark={false} onToggleTheme={toggle} />);
    expect(screen.getByRole("link", { name: "حول دليل" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "الرئيسية" })).not.toHaveAttribute("aria-current");
    const sw = screen.getByRole("switch", { name: t.darkMode }); expect(sw).toHaveAttribute("aria-checked", "false");
    await userEvent.click(sw); expect(toggle).toHaveBeenCalled();
  });
  it("routes parse unknown hashes to home", () => {
    expect(parseRoute("#/features")).toBe("features"); expect(parseRoute("#/nope")).toBe("home"); expect(parseRoute("")).toBe("home");
  });
});

describe("page shell", () => {
  it("is RTL Arabic, loads the theme script from self (CSP-safe) and has no login or upload controls", () => {
    expect(html).toContain('dir="rtl"'); expect(html).toContain('lang="ar"');
    expect(html).toContain('src="/theme-init.js"'); expect(html).not.toMatch(/<script>(?!<)/);   // no inline script
    expect(document.querySelector('input[type="file"], input[type="password"]')).toBeNull();
  });
});
