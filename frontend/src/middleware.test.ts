import { describe, expect, it } from "vitest";
import { NextRequest } from "next/server";
import { middleware } from "./middleware";

const call = (host: string, path: string) => middleware(new NextRequest(`https://${host}${path}`, { headers: { host } }));

describe("admin subdomain routing", () => {
  it("sends Sentry's tunnel straight through, signed in or not", () => {
    const res = call("admin.usebyro.com", "/monitoring");
    expect(res.headers.get("x-middleware-rewrite")).toBeNull();
    expect(res.headers.get("location")).toBeNull();
  });

  it("still rewrites admin pages to /admin and sends signed-out visitors to login", () => {
    const signedOut = call("admin.usebyro.com", "/payouts");
    expect(signedOut.headers.get("location")).toBe("https://admin.usebyro.com/login");
    const req = new NextRequest("https://admin.usebyro.com/payouts", { headers: { host: "admin.usebyro.com", cookie: "admin_access=x" } });
    expect(middleware(req).headers.get("x-middleware-rewrite")).toContain("/admin/payouts");
  });

  it("leaves the public site alone", () => {
    const res = call("www.usebyro.com", "/discover");
    expect(res.headers.get("x-middleware-rewrite")).toBeNull();
    expect(res.headers.get("location")).toBeNull();
  });
});

describe("bare domain", () => {
  it("sends pages to www for good, keeping the path and query", () => {
    const res = call("usebyro.com", "/discover/abc?utm_source=x");
    expect(res.status).toBe(308);
    expect(res.headers.get("location")).toBe("https://www.usebyro.com/discover/abc?utm_source=x");
  });

  it("leaves API calls, form posts and other hosts where they are", () => {
    expect(call("usebyro.com", "/api/send-email").headers.get("location")).toBeNull();
    const post = new NextRequest("https://usebyro.com/discover", { method: "POST", headers: { host: "usebyro.com" } });
    expect(middleware(post).headers.get("location")).toBeNull();
    expect(call("localhost:3000", "/discover").headers.get("location")).toBeNull();
  });
});
