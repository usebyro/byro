import type {Metadata} from 'next'
import {pageMetadata} from '@/lib/seo'
import {FAQS} from '@/lib/faqs'
import {faqPageJsonLd, serializeJsonLd} from '@/lib/faqSchema'

export const metadata: Metadata = pageMetadata({
  title: 'FAQ – Byro',
  description:
    'How Byro works: selling tickets, fees, payouts, paying, refunds, ticket transfers and check-in.',
  path: '/faq',
})

export default function Layout({children}: {children: React.ReactNode}) {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{__html: serializeJsonLd(faqPageJsonLd(FAQS))}} />
      {children}
    </>
  )
}
