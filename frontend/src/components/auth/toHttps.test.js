import { describe, expect, it } from "vitest";
import { toHttps } from "./OnboardingScreen";

describe("toHttps", () => {
  it("adds https to a bare domain", () => expect(toHttps("example.com")).toBe("https://example.com"));
  it("upgrades http to https", () => expect(toHttps("http://example.com/a")).toBe("https://example.com/a"));
  it("leaves https alone and trims spaces", () => expect(toHttps("  https://example.com ")).toBe("https://example.com"));
  it("keeps an empty field empty", () => expect(toHttps("  ")).toBe(""));
});
