import type { Metadata } from "next";

// A private link meant for one person: keep it out of search results.
export const metadata: Metadata = {
  title: "Accept your ticket",
  robots: { index: false, follow: false },
};

export default function TransferLayout({ children }: { children: React.ReactNode }) {
  return children;
}
