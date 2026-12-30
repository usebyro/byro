import type { Metadata } from "next";
import { apiGet } from "@/lib/serverApi";
import { categoryTone, isBrowseCategory } from "@/lib/eventFormat";
import { pageMetadata } from "@/lib/seo";
import DiscoverClient from "./DiscoverClient";

type Props = { searchParams: Promise<{ search?: string | string[]; category?: string | string[] }> };

const first = (v?: string | string[]) => (Array.isArray(v) ? v[0] : v) || "";

async function readParams(searchParams: Props["searchParams"]) {
  const params = await searchParams;
  const category = first(params.category);
  return { search: first(params.search).trim(), category: isBrowseCategory(category) ? category : "" };
}

function loadEvents(search: string, category: string) {
  const query = new URLSearchParams({ sort: "trending", ...(search && { search }), ...(category && { category }) });
  return apiGet<unknown>(`events/?${query}`);
}

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { search, category } = await readParams(searchParams);
  // Search results are endless near-copies of Discover: follow the events, don't index the page.
  const noindex = { index: false, follow: true };
  if (category) {
    const label = categoryTone(category).label;
    const events = await loadEvents(search, category); // same request as the page, so it's shared
    const empty = Array.isArray(events) && events.length === 0;
    return pageMetadata({
      title: `${label} events – Byro`,
      description: `${label} events on Byro. See dates, places and ticket prices, and book in seconds.`,
      path: `/discover?category=${category}`,
      robots: search || empty ? noindex : undefined,
    });
  }
  return pageMetadata({
    title: "Discover events – Byro",
    description: "Find concerts, sports, nightlife and conferences around you. Book tickets in seconds on Byro.",
    path: "/discover",
    robots: search ? noindex : undefined,
  });
}

// Rendered on the server with the first page of events, so the list is in the HTML.
export default async function DiscoverPage({ searchParams }: Props) {
  const { search, category } = await readParams(searchParams);
  const data = await loadEvents(search, category);
  // The key starts the filters afresh when a category link is followed from another Discover page.
  return <DiscoverClient key={category} search={search} initialCategory={category} initialEvents={data} />;
}
