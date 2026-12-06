"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useParams } from "next/navigation";
import API from "@/services/api";

const BTN =
  "inline-flex w-full items-center justify-center rounded-full bg-brand px-6 py-3.5 text-[15px] font-semibold text-white " +
  "transition-[background-color,scale] duration-150 hover:bg-brand-dark active:scale-[0.96] motion-reduce:transition-none sm:w-auto sm:min-w-64 " +
  "focus:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60";

export default function TransferPage() {
  const { key } = useParams();
  const [transfer, setTransfer] = useState(null);
  const [problem, setProblem] = useState("");
  const [accepting, setAccepting] = useState(false);
  const [error, setError] = useState("");
  const [ticketUrl, setTicketUrl] = useState("");

  useEffect(() => {
    let cancelled = false;
    API.getTransfer(key)
      .then((t) => !cancelled && setTransfer(t))
      .catch(() => !cancelled && setProblem("We couldn't find this transfer. The link may be wrong, or the ticket may have been taken back."));
    return () => {
      cancelled = true;
    };
  }, [key]);

  const accept = async () => {
    setAccepting(true);
    setError("");
    try {
      const res = await API.acceptTransfer(key);
      setTicketUrl(res.ticket_url || "");
      setTransfer((t) => ({ ...t, accepted: true, can_accept: false }));
    } catch (err) {
      setError(err?.message || "We couldn't accept this ticket. Please try again.");
    } finally {
      setAccepting(false);
    }
  };

  // The ticket lives on the site, so send people to the same host they are on.
  const ticketHref = ticketUrl ? new URL(ticketUrl, window.location.origin).pathname : "";
  const when = transfer ? [transfer.date, transfer.time].filter(Boolean).join(" · ") : "";
  const done = transfer?.accepted && ticketUrl; // accepted just now, in this tab

  return (
    <main className="min-h-screen bg-white font-body text-ink">
      <header className="mx-auto flex max-w-5xl items-center px-5 py-6 sm:px-8">
        <Link href="/" aria-label="Byro home">
          <Image src="/assets/images/logo.svg" alt="byro" width={80} height={32} className="h-7 w-auto" priority />
        </Link>
      </header>

      {problem ? (
        <section className="mx-auto max-w-md px-5 pb-20 pt-10 sm:px-8">
          <h1 className="font-display text-3xl font-semibold leading-tight">This link can&apos;t be used</h1>
          <p className="mt-3 text-base leading-relaxed text-muted">{problem}</p>
          <Link href="/discover" className={`${BTN} mt-8`}>Browse events</Link>
        </section>
      ) : !transfer ? (
        <p role="status" className="mx-auto max-w-5xl px-5 pt-16 text-sm text-muted sm:px-8">Opening your ticket…</p>
      ) : (
        <section className="mx-auto max-w-md px-5 pb-20 pt-6 sm:px-8 md:pt-14">
          <h1 className="font-display text-[2rem] font-semibold leading-[1.1] tracking-tight text-balance sm:text-4xl">
            {done
              ? "The ticket is yours."
              : transfer.accepted
                ? "This ticket has been accepted."
                : transfer.from_name
                  ? `${transfer.from_name} is giving you a ticket.`
                  : "Someone is giving you a ticket."}
          </h1>

          <div className="mt-6 rounded-2xl border border-line bg-white p-5">
            <p className="font-display text-xl font-semibold leading-snug break-words text-balance">{transfer.event_name}</p>
            {when && <p className="mt-1 text-sm leading-relaxed text-muted">{when}</p>}
            {transfer.location && <p className="text-sm leading-relaxed text-muted">{transfer.location}</p>}
            <p className="mt-3 inline-flex items-center rounded-full bg-mist px-2.5 py-1 text-xs font-medium text-muted">
              {transfer.tier_name}
            </p>
          </div>

          {done ? (
            <div className="mt-8">
              <p className="mb-4 text-sm leading-relaxed text-muted">
                We&apos;ve emailed it to you, QR code included. You can also open it here.
              </p>
              <Link href={ticketHref} className={BTN}>View your ticket</Link>
            </div>
          ) : transfer.can_accept ? (
            <div className="mt-8">
              <p className="mb-4 text-sm leading-relaxed text-muted">
                Accept it and the ticket moves to you. {transfer.from_name || "The sender"}&apos;s copy will stop working.
              </p>
              <button type="button" onClick={accept} disabled={accepting} className={BTN}>
                {accepting ? "Accepting…" : "Accept ticket"}
              </button>
              {error && <p role="alert" className="mt-4 text-sm text-red-600">{error}</p>}
            </div>
          ) : (
            <div className="mt-8">
              <p role="status" className="text-sm leading-relaxed text-muted">{transfer.message}</p>
              <Link href="/discover" className={`${BTN} mt-6`}>Browse events</Link>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
