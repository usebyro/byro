import { describe, expect, it } from "vitest";
import { messageText, sanitizeMessageHtml } from "./messageFormat";

describe("message preview html", () => {
  it("keeps what the editor makes", () => {
    const out = sanitizeMessageHtml('<h2>News</h2><p>Hi <strong>all</strong> <em>you</em> <a href="https://example.com/a?x=1&amp;y=2">link</a></p><ul><li><p>one</p></li></ul><hr>');
    expect(out).toContain("<h2>News</h2>");
    expect(out).toContain("<strong>all</strong>");
    expect(out).toContain("<em>you</em>");
    expect(out).toContain("<ul><li><p>one</p></li></ul>");
    expect(out).toContain('href="https://example.com/a?x=1&amp;y=2"');
    expect(out).toContain('rel="noopener noreferrer"');
  });

  it("removes scripts, handlers, styles and other tags, keeping the words", () => {
    const out = sanitizeMessageHtml('<p onclick="x()" style="color:red">Hi<script>alert(1)</script><img src=x onerror=alert(1)></p><iframe src="https://evil"></iframe><div class="a">loose</div>');
    for (const bad of ["<script", "alert", "onclick", "style=", "<img", "onerror", "<iframe", "<div", "evil"]) expect(out).not.toContain(bad);
    expect(out).toContain("<p>Hi</p>");
    expect(out).toContain("loose");
  });

  it("only lets http and https links through", () => {
    for (const url of ["javascript:alert(1)", "data:text/html,x", "//evil.com", "mailto:a@b.c"]) {
      expect(sanitizeMessageHtml(`<p><a href="${url}">x</a></p>`)).not.toContain("href");
    }
  });

  it("counts the words, not the tags", () => {
    expect(messageText("<p>Hello <strong>world</strong></p><ul><li><p>one</p></li></ul>")).toBe("Hello worldone");
    expect(messageText("<p></p>")).toBe("");
    expect(messageText("")).toBe("");
  });
});
