import { describe, expect, it } from "vitest";
import { splitCitations } from "../src/utils/citations";

describe("splitCitations", () => {
  it("splits text and grouped citations", () => {
    expect(splitCitations("أ [S1] ب [S2, S3] ج")).toEqual([
      { kind: "text", text: "أ " }, { kind: "cite", ranks: [1] }, { kind: "text", text: " ب " },
      { kind: "cite", ranks: [2, 3] }, { kind: "text", text: " ج" }]);
  });
  it("supports the Arabic comma", () => { expect(splitCitations("[S1،S2]")).toEqual([{ kind: "cite", ranks: [1, 2] }]); });
  it("leaves unrelated brackets alone", () => { expect(splitCitations("[1] [abc]")).toEqual([{ kind: "text", text: "[1] [abc]" }]); });
});
