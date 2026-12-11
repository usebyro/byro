import { describe, expect, it } from "vitest";
import { toLinkHref } from "./RichTextEditor";

describe("toLinkHref", () => {
  it("adds https:// when it is missing and keeps http(s) addresses", () => {
    expect(toLinkHref("example.com")).toBe("https://example.com");
    expect(toLinkHref(" www.example.com/a?b=1 ")).toBe("https://www.example.com/a?b=1");
    expect(toLinkHref("http://example.com")).toBe("http://example.com");
    expect(toLinkHref("//example.com")).toBe("https://example.com");
  });

  it("refuses anything else", () => {
    for (const bad of ["javascript:alert(1)", "data:text/html,x", "mailto:a@b.c", "", "  ", "two words.com", 'a.com/"x']) {
      expect(toLinkHref(bad)).toBe("");
    }
  });
});
