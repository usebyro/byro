"use client";
import { useEffect, useState, Suspense } from "react";
import Link from "next/link";
import { useSearchParams, useRouter } from "next/navigation";
import API from "@/services/api";
import { trackPurchase, ticketItem } from "@/lib/analytics";
import { openPaymentSupport } from "@/lib/support";
import { HugeiconsIcon } from "@hugeicons/react";
import { BadgeCheckIcon, CircleXIcon } from "@hugeicons/core-free-icons";

function PaymentCallbackContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const reference = searchParams.get("reference") || searchParams.get("trxref");
  const [status, setStatus] = useState(reference ? "verifying" : "failed");
  const [cancelledMsg, setCancelledMsg] = useState("");

  useEffect(() => {
    if (!reference) return;

    API.verifyPayment(reference)
      .then((data) => {
        if (data.status === "event_cancelled") {
          // The organiser cancelled while this buyer was paying: no ticket, the ticket price comes back.
          setCancelledMsg(data.message || "This event was cancelled before your payment went through.");
          setStatus("cancelled");
        } else if (data.status === "success") {
          const ticket = data.tickets?.[0];
          const payment = data.payment;
          const event = payment?.event || {};

          // Count the sale now that Paystack says it was paid. trackPurchase sends it once per reference, so a
          // reload or a second tab can't count it again. Items are the issued tickets, one line per tier.
          const tickets = data.tickets || [];
          const byTier = new Map();
          for (const t of tickets) {
            const k = t.tier_name || "General admission";
            const line = byTier.get(k) || { name: k, price: Number(t.tier_price ?? t.ticket_price) || 0, quantity: 0 };
            line.quantity += 1;
            byTier.set(k, line);
          }
          const eventId = event?.id ?? ticket?.event;
          trackPurchase({
            transactionId: reference,
            items: [...byTier.values()].map((l) =>
              ticketItem({ id: eventId, name: event?.name || ticket?.event_name || "", category: event?.category || ticket?.event_category }, l, l.quantity),
            ),
            value: Number(payment?.amount) || 0,
            // Byro's fee as the backend recorded it for this payment.
            serviceFee: payment?.metadata?.service_fee != null ? Number(payment.metadata.service_fee) : undefined,
            eventId,
            eventSlug: event?.slug || ticket?.event_slug,
            organiserId: event?.owner,
          });

          const ticketData = {
            attendeeName: payment?.customer_name || "",
            attendeeEmail: payment?.customer_email || ticket?.current_owner_email || "",
            eventName: event?.name || ticket?.event_name || "",
            eventDate: event?.day || ticket?.event_date || "",
            timeFrom: event?.time_from || ticket?.event_time || "",
            eventLocation: event?.location || ticket?.event_location || "",
            virtualLink: event?.virtual_link || ticket?.event_virtual_link || "",
            ticketId: ticket?.ticket_id || ticket?.id,
          };

          localStorage.setItem("ticketData", JSON.stringify(ticketData));

          // Confirmation email is sent by the backend (Django verify_payment).
          // Do not send it here to avoid duplicates.

          setStatus("success");
          setTimeout(() => router.push("/order-confirmed"), 1500);
        } else {
          setStatus("failed");
        }
      })
      .catch((err) => {
        const msg = err?.response?.data?.error || err?.message || "Unknown error";
        console.error("Verification failed:", msg, err?.response?.data);
        setStatus("failed");
      });
  }, [reference, router]);

  if (status === "verifying") {
    return (
      <div className="min-h-screen bg-white flex flex-col items-center justify-center gap-4">
        <div className="animate-spin rounded-full h-14 w-14 border-b-2 border-green-500"></div>
        <p className="text-gray-600 text-lg">Verifying your payment...</p>
      </div>
    );
  }

  if (status === "cancelled") {
    return (
      <div className="min-h-screen bg-white flex flex-col items-center justify-center gap-4 px-6 text-center">
        <h2 className="text-2xl font-bold text-gray-900">This event was cancelled</h2>
        <p className="text-gray-600 max-w-md">{cancelledMsg}</p>
        <p className="text-sm text-gray-500 max-w-md">
          We&apos;ll email you when your ticket price is refunded. Byro&apos;s service fee and the payment processing charge aren&apos;t refundable.
        </p>
        <button
          onClick={() => router.push("/")}
          className="mt-2 px-6 py-3 bg-green-500 text-white rounded-xl font-semibold hover:bg-green-600 transition-colors"
        >
          Back to Byro
        </button>
      </div>
    );
  }

  if (status === "success") {
    return (
      <div className="min-h-screen bg-white flex flex-col items-center justify-center gap-4">
        <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center">
          <HugeiconsIcon icon={BadgeCheckIcon} size={40} color="#22c55e" />
        </div>
        <h2 className="text-2xl font-bold text-gray-900">Payment confirmed</h2>
        <p className="text-gray-600">Taking you to your ticket…</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white flex flex-col items-center justify-center gap-4">
      <div className="w-20 h-20 bg-red-100 rounded-full flex items-center justify-center">
        <HugeiconsIcon icon={CircleXIcon} size={40} color="#ef4444" />
      </div>
      <h2 className="text-2xl font-bold text-gray-900">We couldn&apos;t confirm your payment</h2>
      <p className="text-gray-600 max-w-md text-center px-6">
        If you were debited, don&apos;t panic. Contact support and we&apos;ll sort it out.
      </p>
      {reference && <p className="text-sm text-gray-500">Reference: {reference}</p>}
      <div className="mt-2 flex flex-wrap items-center justify-center gap-3">
        <button
          onClick={() => router.back()}
          className="px-6 py-3 border border-gray-300 text-gray-900 rounded-xl font-semibold hover:bg-gray-50 transition-colors"
        >
          Try again
        </button>
        <button
          onClick={() => openPaymentSupport({ reference })}
          className="px-6 py-3 bg-brand text-white rounded-xl font-semibold hover:brightness-90 transition-[filter]"
        >
          Contact support
        </button>
      </div>
      <Link href="/" className="text-sm text-gray-500 underline underline-offset-2 hover:text-gray-900">
        Back to home
      </Link>
    </div>
  );
}

export default function PaymentCallbackPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-white flex items-center justify-center">
          <div className="animate-spin rounded-full h-14 w-14 border-b-2 border-green-500"></div>
        </div>
      }
    >
      <PaymentCallbackContent />
    </Suspense>
  );
}
