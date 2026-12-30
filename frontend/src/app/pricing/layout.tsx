import type {Metadata} from 'next'
import {pageMetadata} from '@/lib/seo'

export const metadata: Metadata = pageMetadata({
  title: 'Pricing – Byro',
  description:
    'Hosting on Byro is free. Free events cost nothing for you or your guests, and paid events have a small fee per ticket sold. See what you take home.',
  path: '/pricing',
})

export default function Layout({children}: {children: React.ReactNode}) {
  return <>{children}</>
}
