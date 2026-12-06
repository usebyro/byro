import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import TrendingEvents from "./TrendingEvents";

const event = (n: number) => ({
  slug: `event-${n}`,
  name: `Event ${n}`,
  day: "2026-12-20",
  time_from: "18:00:00",
  location: "Lagos",
  ticket_price: "5000.00",
});

describe("landing page events", () => {
  it("every event tile links to that event, not the generic Discover page", () => {
    const events = [1, 2, 3].map(event);
    const { container } = render(<TrendingEvents events={events as never} />);
    const hrefs = Array.from(container.querySelectorAll("a")).map((a) => a.getAttribute("href"));
    for (const e of events) {
      expect(hrefs).toContain(`/discover/${e.slug}`);
    }
    // The only plain /discover link left is the "See all events" button
    expect(hrefs.filter((h) => h === "/discover")).toHaveLength(1);
  });
});
