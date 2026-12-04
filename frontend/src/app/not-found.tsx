import type { Metadata } from "next";
import Link from "next/link";
import Image from "next/image";
import { HugeiconsIcon } from "@hugeicons/react";
import { Home01Icon, Search01Icon } from "@hugeicons/core-free-icons";

// Next sends the 404 status for notFound(). This keeps these pages out of search results too.
export const metadata: Metadata = {
  title: "Page not found",
  robots: { index: false, follow: false },
};

export default function NotFound() {
  return (
    <div className="min-h-screen bg-[#EEF2FF] flex flex-col">
      <div className="p-6">
        <Link href="/">
          <Image src="/assets/images/logo.svg" alt="byro" width={72} height={28} />
        </Link>
      </div>

      <div className="flex-1 flex flex-col items-center justify-center px-4 pb-16 -mt-8">
        <h1
          className="text-[96px] sm:text-[120px] font-black text-gray-900 leading-none mb-3 select-none"
          style={{ fontFamily: "Georgia, 'Times New Roman', serif" }}
        >
          404
        </h1>

        <h2 className="text-2xl sm:text-3xl font-bold text-gray-900 mb-3 text-center">
          We lost that page in the crowd
        </h2>

        <p className="text-gray-500 text-center max-w-sm text-sm leading-relaxed mb-9">
          We couldn&apos;t find that page. The link may be broken, or the event may have been removed.
        </p>

        <div className="flex items-center gap-3 flex-wrap justify-center">
          <Link
            href="/discover"
            className="flex items-center gap-2 bg-blue-600 text-white font-semibold px-6 py-3 rounded-full hover:bg-blue-700 transition-colors text-sm"
          >
            <HugeiconsIcon icon={Search01Icon} size={16} color="white" />
            Browse events
          </Link>
          <Link
            href="/"
            className="flex items-center gap-2 border border-blue-200 text-blue-600 bg-white font-semibold px-6 py-3 rounded-full hover:bg-blue-50 transition-colors text-sm"
          >
            <HugeiconsIcon icon={Home01Icon} size={16} color="#2563eb" />
            Back to home
          </Link>
        </div>
      </div>
    </div>
  );
}
