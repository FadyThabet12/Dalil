import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, errorText } from "../src/services/api";
import { t } from "../src/utils/i18n";

afterEach(() => vi.restoreAllMocks());
const mock = (status: number, body: unknown) => vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(status === 204 ? null : JSON.stringify(body), { status }));

describe("api", () => {
  it("posts the question as JSON without any auth header", async () => {
    const f = mock(200, { status: "answered" }); await api.ask("سؤال");
    const init = f.mock.calls[0][1]!; expect(init.method).toBe("POST"); expect(JSON.parse(init.body as string)).toEqual({ question: "سؤال" });
    expect(JSON.stringify(init.headers)).not.toMatch(/authorization/i);
  });
  it("maps server errors to ApiError and safe Arabic text", async () => {
    mock(429, { error: { code: "rate_limited" } });
    await expect(api.ask("x")).rejects.toMatchObject({ status: 429, code: "rate_limited" });
    expect(errorText(new ApiError(429, "r"), t)).toBe(t.rateLimited); expect(errorText(new ApiError(503, "u"), t)).toBe(t.unavailable);
    expect(errorText(new ApiError(500, "stack"), t)).toBe(t.error); expect(errorText(new Error("x"), t)).toBe(t.error);
  });
  it("network failure becomes ApiError(0); examples fail soft", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("down"));
    await expect(api.ask("x")).rejects.toBeInstanceOf(ApiError); expect(await api.examples()).toEqual([]);
  });
  it("feedback accepts 204", async () => { mock(204, null); await expect(api.feedback("up", "answered")).resolves.toBeUndefined(); });
});
