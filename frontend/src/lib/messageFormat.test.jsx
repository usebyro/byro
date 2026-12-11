import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import FormattedMessage, { addLink, messageBlocks, toggleBullets, wrapSelection } from "./messageFormat";

const show = (body) => render(<div data-testid="out"><FormattedMessage body={body} /></div>).container;

describe("message formatting", () => {
  it("makes bold, italic and links", () => {
    const c = show("**Big news** and _small print_. Read [the details](https://example.com/a_b).");
    expect(c.querySelector("strong")).toHaveTextContent("Big news");
    expect(c.querySelector("em")).toHaveTextContent("small print");
    const a = c.querySelector("a");
    expect(a).toHaveAttribute("href", "https://example.com/a_b");
    expect(a).toHaveTextContent("the details");
    expect(a).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("groups lines starting with a dash into a list, after a lead-in line", () => {
    const c = show("Bring:\n- a laptop\n- **your** ID");
    expect(c.querySelectorAll("li")).toHaveLength(2);
    expect(c.querySelector("li strong")).toHaveTextContent("your");
    expect(c).toHaveTextContent("Bring:");
  });

  it("never turns typed HTML or other link types into markup", () => {
    const c = show('<script>x()</script> <b>hi</b> [x](javascript:alert(1))');
    expect(c.querySelector("script")).toBeNull();
    expect(c.querySelector("b")).toBeNull();
    expect(c.querySelector("a")).toBeNull();
    expect(c).toHaveTextContent("<script>x()</script>");
  });

  it("leaves underscores inside words alone and keeps plain text as it is", () => {
    const c = show("Use snake_case_names today.\nSecond line.\n\nNew paragraph.");
    expect(c.querySelector("em")).toBeNull();
    expect(c.querySelectorAll("p")).toHaveLength(2);
    expect(c.querySelector("br")).not.toBeNull();
    expect(messageBlocks("")).toEqual([]);
  });
});

describe("formatting buttons", () => {
  it("wraps the selection, or a placeholder when nothing is selected, and keeps it selected", () => {
    expect(wrapSelection("Hello world", 6, 11, "**", "bold text")).toEqual({ text: "Hello **world**", from: 8, to: 13 });
    expect(wrapSelection("Hi ", 3, 3, "_", "italic text")).toEqual({ text: "Hi _italic text_", from: 4, to: 15 });
  });

  it("turns the selection into a link and selects the address to type over", () => {
    const r = addLink("See the details now", 4, 15);
    expect(r.text).toBe("See [the details](https://) now");
    expect(r.text.slice(r.from, r.to)).toBe("https://");
    expect(addLink("", 0, 0).text).toBe("[link text](https://)");
  });

  it("adds and removes bullets on every selected line", () => {
    const on = toggleBullets("Intro\nOne\nTwo\nOutro", 6, 12);
    expect(on.text).toBe("Intro\n- One\n- Two\nOutro");
    expect(toggleBullets(on.text, on.from, on.to).text).toBe("Intro\nOne\nTwo\nOutro");
    expect(toggleBullets("", 0, 0)).toEqual({ text: "- ", from: 2, to: 2 });
    expect(toggleBullets("First line", 0, 0).text).toBe("- First line");
  });
});
