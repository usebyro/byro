import type { Metadata } from "next";
import { SITE_URL } from "./site";

/**
 * Metadata for a public page. Next replaces `openGraph` and `twitter` whole instead of merging them with
 * the root layout's, so a page that sets only a title loses its preview image. This sets all of it.
 */
export function pageMetadata({
  title,
  description,
  path,
  robots,
}: {
  title: string;
  description: string;
  path: string;
  robots?: Metadata["robots"];
}): Metadata {
  const image = { url: "/og-image.png", width: 1200, height: 630, alt: "Byro: Go out. Keep the memory." };
  return {
    title: { absolute: title },
    description,
    alternates: { canonical: path },
    openGraph: { type: "website", siteName: "Byro", locale: "en_NG", url: path, title, description, images: [image] },
    twitter: { card: "summary_large_image", title, description, images: [image.url], creator: "@usebyro" },
    ...(robots ? { robots } : {}),
  };
}

const ORGANIZATION_ID = `${SITE_URL}/#organization`;

/** Who Byro is, for search engines and AI assistants. The profiles match the ones linked in the footer. */
export const siteJsonLd = [
  {
    "@context": "https://schema.org",
    "@type": "Organization",
    "@id": ORGANIZATION_ID,
    name: "Byro",
    legalName: "Byro Ticketing Solutions",
    url: SITE_URL,
    logo: `${SITE_URL}/favicon_io/android-chrome-512x512.png`,
    description:
      "Byro is an events and ticketing platform based in Nigeria. People find events, buy tickets and collect a stamp for each one they attend. Organisers create events, sell tickets and check guests in.",
    address: { "@type": "PostalAddress", addressCountry: "NG" },
    contactPoint: { "@type": "ContactPoint", contactType: "customer support", email: "support@usebyro.com" },
    sameAs: ["https://x.com/usebyro", "https://instagram.com/usebyro_", "https://www.tiktok.com/@usebyro_"],
  },
  {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "@id": `${SITE_URL}/#website`,
    name: "Byro",
    url: SITE_URL,
    publisher: { "@id": ORGANIZATION_ID },
  },
];

type Profile = {
  handle?: string;
  display_name?: string;
  bio?: string;
  avatar_url?: string | null;
  location?: string;
  website?: string;
  instagram?: string;
  twitter?: string;
  linkedin?: string;
};

/** An organiser's page as structured data, using only what the page itself shows. */
export function profileJsonLd(profile: Profile, pageUrl: string) {
  const sameAs = [
    profile.website,
    profile.instagram && `https://instagram.com/${profile.instagram}`,
    profile.twitter && `https://x.com/${profile.twitter}`,
    profile.linkedin && `https://linkedin.com/in/${profile.linkedin}`,
  ].filter(Boolean);
  return {
    "@context": "https://schema.org",
    "@type": "ProfilePage",
    url: pageUrl,
    mainEntity: {
      "@type": "Organization",
      name: profile.display_name || profile.handle,
      ...(profile.handle && { alternateName: `@${profile.handle}` }),
      url: pageUrl,
      ...(profile.bio?.trim() && { description: profile.bio.trim() }),
      ...(profile.avatar_url && { image: profile.avatar_url }),
      ...(profile.location && { location: { "@type": "Place", name: profile.location } }),
      ...(sameAs.length && { sameAs }),
    },
  };
}
