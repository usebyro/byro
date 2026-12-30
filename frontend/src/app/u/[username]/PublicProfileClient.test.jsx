import { renderToString } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import PublicProfileClient from "./PublicProfileClient";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("@/services/api", () => ({ default: {} }));
vi.mock("@/components/Navbar", () => ({ default: () => null }));
vi.mock("@/components/Footer", () => ({ default: () => null }));
vi.mock("@/components/community/FollowButton", () => ({ default: () => null }));
vi.mock("@/components/ReportButton", () => ({ default: () => null }));

const profile = { handle: "quest", display_name: "Quest House", bio: "Meet new people", followers_count: 15 };
const evt = { name: "Presentation Night", slug: "abc", owner_handle: "Quest", day: "2020-01-01", time_from: "16:00:00", location: "", ticket_price: "0", category: "other" };

describe("organiser page HTML from the server", () => {
  it("has the name, bio and links to events, past ones included", () => {
    const html = renderToString(
      <PublicProfileClient username="quest" initialProfile={profile} initialEvents={[evt, { ...evt, slug: "zzz", owner_handle: "someone-else" }]} />,
    );
    expect(html).toContain("Quest House");
    expect(html).toContain("Meet new people");
    expect(html).toContain('href="/discover/abc"');
    expect(html).not.toContain("/discover/zzz");
  });

  it("shows loading when the server had nothing to give", () => {
    expect(renderToString(<PublicProfileClient username="quest" />)).toContain("Loading");
  });
});
