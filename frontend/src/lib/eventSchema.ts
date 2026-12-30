import { eventState, zonedIso, type EventTiming } from "./eventStatus";

/**
 * schema.org Event data for a public event page.
 *
 * Dates stay as the organiser set them. schema.org has no "ended" status, so a finished event stays
 * EventScheduled with its past dates; only a cancelled one says EventCancelled. Neither carries a
 * ticket offer, because there is nothing left to buy.
 */

type JsonLdEvent = EventTiming & {
  name?: string;
  description?: string;
  location?: string;
  virtual_link?: string | null;
  link_hidden?: boolean;
  event_image_url?: string | null;
  event_image?: string | null;
  hosted_by?: string;
  owner_handle?: string;
  ticket_price?: number | string | null;
  created_at?: string | null;
  is_sold_out?: boolean;
  sales_closed?: boolean;
  tiers?: { name?: string; price: number | string; remaining?: number | null }[];
};

export function toPlainText(html?: string | null): string {
  if (!html) return "";
  return html
    .replace(/<[^>]*>/g, " ")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/\s+/g, " ")
    .trim();
}

/** Escape <, > and & so event-controlled text can't break out of the <script> tag. */
export function serializeJsonLd(obj: unknown): string {
  return JSON.stringify(obj).replace(/</g, "\\u003c").replace(/>/g, "\\u003e").replace(/&/g, "\\u0026");
}

/**
 * Start and end with the event's UTC offset, so nobody reads a Lagos time as their own. The end is left out
 * when it isn't known (missing, or the same as the start), and lands on the next day for a night event.
 */
function eventDates(event: JsonLdEvent) {
  const { day, time_from: from, time_to: to, timezone } = event;
  if (!day) return {};
  const startDate = (from && zonedIso(day, from, timezone)) || day;
  if (!from || !to || to.slice(0, 5) === from.slice(0, 5)) return { startDate };
  const endDate = zonedIso(day, to, timezone, to < from ? 1 : 0);
  return { startDate, ...(endDate && { endDate }) };
}

/** One offer per ticket type, or a single offer from the event's own price. */
function eventOffers(event: JsonLdEvent, pageUrl: string) {
  const offer = (price: number | string, soldOut: boolean, name?: string) => ({
    "@type": "Offer",
    ...(name && { name }),
    price: String(price),
    priceCurrency: "NGN",
    availability: soldOut ? "https://schema.org/SoldOut" : "https://schema.org/InStock",
    url: pageUrl,
    ...(event.created_at ? { validFrom: event.created_at } : {}),
  });
  const allGone = Boolean(event.is_sold_out);
  if (event.tiers?.length) return event.tiers.map((t) => offer(t.price, allGone || t.remaining === 0, t.name));
  return event.ticket_price != null ? offer(event.ticket_price, allGone) : null;
}

function resolveImageUrl(event: JsonLdEvent, apiBase?: string) {
  const raw = event.event_image_url || event.event_image;
  if (!raw) return null;
  if (raw.startsWith("http")) return raw;
  const base = (apiBase || "https://byro-production.up.railway.app").replace(/\/api\/?$/, "");
  return `${base}${raw}`;
}

export function buildEventJsonLd(
  event: JsonLdEvent | null | undefined,
  pageUrl: string,
  siteUrl: string,
  now: Date = new Date(),
  apiBase?: string,
) {
  if (!event) return null;
  const state = eventState(event, now);
  const isVirtual = Boolean(event.virtual_link || event.link_hidden);
  const organizerName = event.hosted_by || event.owner_handle;

  const jsonLd: Record<string, unknown> = {
    "@context": "https://schema.org",
    "@type": "Event",
    name: event.name || "Event",
    url: pageUrl,
    eventStatus: state === "cancelled" ? "https://schema.org/EventCancelled" : "https://schema.org/EventScheduled",
    eventAttendanceMode: isVirtual
      ? "https://schema.org/OnlineEventAttendanceMode"
      : "https://schema.org/OfflineEventAttendanceMode",
  };

  const description = toPlainText(event.description);
  if (description) jsonLd.description = description.slice(0, 500);

  Object.assign(jsonLd, eventDates(event));

  const imageUrl = resolveImageUrl(event, apiBase);
  if (imageUrl) jsonLd.image = [imageUrl];

  if (isVirtual) {
    jsonLd.location = { "@type": "VirtualLocation", url: event.virtual_link || pageUrl };
  } else if (event.location) {
    jsonLd.location = { "@type": "Place", name: toPlainText(event.location), address: toPlainText(event.location) };
  }

  if (organizerName) {
    jsonLd.organizer = {
      "@type": "Organization",
      name: organizerName,
      ...(event.owner_handle && { url: `${siteUrl}/u/${event.owner_handle}` }),
    };
  }

  // Nothing to buy once it's over, cancelled, or closed to new sales.
  const offers = state === "upcoming" && !event.sales_closed ? eventOffers(event, pageUrl) : null;
  if (offers) jsonLd.offers = offers;

  return jsonLd;
}
