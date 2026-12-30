import type {Metadata} from 'next'

// Canonical and share details are set by each page, so an event never inherits Discover's.
export const metadata: Metadata = {
  title: {absolute: 'Discover events – Byro'},
  description: 'Find concerts, sports, nightlife and conferences around you. Book tickets in seconds on Byro.',
}

export default function DiscoverLayout({children}: {children: React.ReactNode}) {
  return <>{children}</>
}
