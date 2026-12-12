import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, errorText, request, tokenStore } from "../src/services/api";
import { t } from "../src/utils/i18n";

afterEach(() => { vi.restoreAllMocks(); tokenStore.clear(); });
const mock = (status: number, body: unknown) => vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(body), { status }));

describe("api client", () => {
  it("sends the bearer token", async () => {
    tokenStore.set("abc"); const f = mock(200, { ok: 1 }); await request("/x");
    expect((f.mock.calls[0][1]!.headers as Headers).get("Authorization")).toBe("Bearer abc");
  });
  it("maps backend errors and clears token + notifies on 401", async () => {
    tokenStore.set("abc"); mock(401, { error: { code: "unauthorized", message: "no" } });
    const fn = vi.fn(); window.addEventListener("adip:unauthorized", fn);
    await expect(request("/x")).rejects.toMatchObject({ status: 401, code: "unauthorized" });
    expect(tokenStore.get()).toBeNull(); expect(fn).toHaveBeenCalled();
  });
  it("turns network failures into ApiError(0)", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("x"));
    await expect(request("/x")).rejects.toBeInstanceOf(ApiError);
  });
  it("shows safe Arabic messages", () => {
    expect(errorText(new ApiError(429, "rate_limited", "x"), t)).toBe(t.rateLimited);
    expect(errorText(new ApiError(503, "u", "x"), t)).toBe(t.unavailable);
    expect(errorText(new ApiError(500, "e", "stack trace"), t)).toBe(t.genericError);
  });
});
