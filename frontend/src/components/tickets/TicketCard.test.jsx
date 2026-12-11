import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import TicketCard from "./TicketCard";

vi.mock("html-to-image", () => ({ toPng: vi.fn() }));
vi.mock("@/services/api", () => ({
  default: { getTicketQrUrl: () => "/qr", getTicketCalendarUrl: () => "/cal" },
}));
globalThis.fetch = vi.fn(() => Promise.reject(new Error("offline")));

const ticket = (over = {}) => ({
  ticket_id: "t1", event_name: "Paint & Yap", event_date: "2099-01-01", event_time: "18:00:00",
  event_location: "Lagos", tier_name: "General", payment_status: "paid", qr_token: "q",
  current_owner_name: "Ada Obi", current_owner_email: "ada@example.com",
  ticket_price: "5000.00", price_paid: "5000.00", ...over,
});

describe("ticket card price", () => {
  it("shows the listed price when no code was used", () => {
    render(<TicketCard ticket={ticket()} />);
    expect(screen.getByText("₦5,000")).toBeInTheDocument();
    expect(screen.queryByText(/Listed price/)).not.toBeInTheDocument();
  });

  it("shows what was paid after a discount code, with the listed price crossed out", () => {
    render(<TicketCard ticket={ticket({ price_paid: "4000.00" })} />);
    expect(screen.getByText(/₦4,000/)).toBeInTheDocument();
    expect(screen.getByText(/Listed price/).parentElement).toHaveTextContent("₦5,000");
  });

  it("says Free when a code covered the whole price", () => {
    render(<TicketCard ticket={ticket({ price_paid: "0.00" })} />);
    expect(screen.getByText(/Free/)).toBeInTheDocument();
    expect(screen.getByText(/Listed price/).parentElement).toHaveTextContent("₦5,000");
  });

  it("still works with a response that has no price_paid", () => {
    render(<TicketCard ticket={ticket({ price_paid: undefined })} />);
    expect(screen.getByText("₦5,000")).toBeInTheDocument();
  });
});
