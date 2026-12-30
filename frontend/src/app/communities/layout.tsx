import type {Metadata} from 'next'
import {pageMetadata} from '@/lib/seo'

export const metadata: Metadata = pageMetadata({
  title: 'Communities – Byro',
  description:
    'Find the organisers and communities behind events on Byro. See what they are planning next and follow the ones you like.',
  path: '/communities',
})

export default function CommunitiesLayout({children}: {children: React.ReactNode}) {
  return <>{children}</>
}
