import { withSentryConfig } from '@sentry/nextjs';
import type { NextConfig } from 'next';
import withBundleAnalyzer from '@next/bundle-analyzer';

const withAnalyzer = withBundleAnalyzer({
  enabled: process.env.ANALYZE === 'true',
});

// Set by `npm run build:cf`. The Cloudflare Worker has a script size cap, so its server leaves Sentry's server SDK out.
const isCloudflare = process.env.BYRO_TARGET === 'cloudflare';

const nextConfig: NextConfig = {
  env: { BYRO_TARGET: process.env.BYRO_TARGET ?? '' },
  turbopack: {
    root: __dirname,
    ...(isCloudflare && {
      resolveAlias: {
        '@sentry/nextjs': { browser: '@sentry/nextjs', default: './src/lib/sentry-server-stub.ts' },
      },
    }),
  },
  // Always put the title, description and canonical in <head>. By default Next may stream them after the page
  // body for crawlers it doesn't list, which includes the AI search bots. The pages wait for the same data anyway.
  htmlLimitedBots: /.*/,
  images: {
    formats: ['image/avif', 'image/webp'],
    // Next 16 refuses to optimise images served from localhost. Allow it in dev
    // only, so uploads from the local backend (localhost:8000) show up.
    dangerouslyAllowLocalIP: process.env.NODE_ENV === 'development',
    remotePatterns: [
      {
        protocol: 'https',
        hostname: 'byro-32ux.onrender.com',
        pathname: '/**',
      },
    
      {
        protocol: 'https',
        hostname: 'byro-production.up.railway.app',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: 'byro.onrender.com',
        pathname: '/**',
      },
      {
        protocol: 'http',
        hostname: 'localhost',
        port: '8000',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: 'www.usebyro.com',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: 'usebyro.com',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: 'fzskkmpslegcicobaamt.supabase.co',
        pathname: '/**',
      },
      {
        protocol: 'https',
        hostname: 'res.cloudinary.com',
        pathname: '/**',
      },
    ],
  },
  async headers() {
    return [
      {
        // The buyer's order link carries their access token in the address. Keep it out of the Referer
        // header so it can't reach another site through a link or an embedded image on the page.
        source: '/merch-order/:path*',
        headers: [{ key: 'Referrer-Policy', value: 'no-referrer' }],
      },
    ];
  },
  async redirects() {
    return [
      {
        // Only on the main site. next.config redirects run before
        // middleware.ts, so without this guard the admin subdomain's
        // "/events" (meant to be rewritten to "/admin/events") gets
        // hijacked by this rule and sent to the public /home page instead.
        source: '/events',
        destination: '/discover',
        permanent: true,
        missing: [{ type: 'host', value: 'admin.usebyro.com' }],
      },
      {
        // Old browse page and payment-link form; Discover replaced them.
        source: '/events/browse',
        destination: '/discover',
        permanent: true,
        missing: [{ type: 'host', value: 'admin.usebyro.com' }],
      },
      {
        source: '/:path(payment|payment-page)',
        destination: '/discover',
        permanent: true,
      },
      {
        // A claim link needs its token; the bare path has nothing to show.
        source: '/claim',
        destination: '/login',
        permanent: false,
      },
      {
        source: '/ticket-confirmation',
        destination: '/order-confirmed',
        permanent: true,
      },
    ];
  },
};

export default isCloudflare ? withAnalyzer(nextConfig) : withSentryConfig(withAnalyzer(nextConfig), {
  // For all available options, see:
  // https://www.npmjs.com/package/@sentry/webpack-plugin#options

  org: "byro-me",

  project: "javascript-nextjs",

  // Only print logs for uploading source maps in CI
  silent: !process.env.CI,

  // For all available options, see:
  // https://docs.sentry.io/platforms/javascript/guides/nextjs/manual-setup/

  // Upload a larger set of source maps for prettier stack traces (increases build time)
  widenClientFileUpload: true,

  // Route browser requests to Sentry through a Next.js rewrite to circumvent ad-blockers.
  // This can increase your server load as well as your hosting bill.
  // Note: Check that the configured route will not match with your Next.js middleware, otherwise reporting of client-
  // side errors will fail.
  tunnelRoute: "/monitoring",

  webpack: {
    // Enables automatic instrumentation of Vercel Cron Monitors. (Does not yet work with App Router route handlers.)
    // See the following for more information:
    // https://docs.sentry.io/product/crons/
    // https://vercel.com/docs/cron-jobs
    automaticVercelMonitors: true,

    // Tree-shaking options for reducing bundle size
    treeshake: {
      // Automatically tree-shake Sentry logger statements to reduce bundle size
      removeDebugLogging: true,
    },
  },
});
