import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import CheckoutModal from "./CheckoutModal";
import API from "@/services/api";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), replace: vi.fn() }) }));
vi.mock("next/script", () => ({ default: () => null }));
vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));
vi.mock("@/lib/analytics", () => ({
  trackAddToCart: vi.fn(), trackBeginCheckout: vi.fn(), trackFreeTicket: vi.fn(), ticketItem: vi.fn(() => ({})),
}));
vi.mock("@/services/api", () => ({
  default: { validatePromoCode: vi.fn(), getFormQuestions: vi.fn(() => Promise.resolve([])) },
}));

const event = {
  id: 1, slug: "paint-yap", name: "Paint & Yap", ticket_price: 5000, category: "social", day: "2099-01-01",
  time_from: "18:00", time_to: "21:00", location: "Lagos",
} as never;
const tiers = [{ id: 12, name: "General", price: 5000 }] as never;

beforeEach(() => vi.clearAllMocks());

describe("checkout: discount code from the link", () => {
  it("checks the code once as checkout opens", async () => {
    (API.validatePromoCode as ReturnType<typeof vi.fn>).mockResolvedValue({
      code: "EARLYBIRD", discount_type: "percentage", amount: "20",
    });
    render(<CheckoutModal event={event} tiers={tiers} onClose={() => {}} initialPromo="earlybird" />);
    await waitFor(() => expect(API.validatePromoCode).toHaveBeenCalledWith("paint-yap", "earlybird"));
    expect(API.validatePromoCode).toHaveBeenCalledTimes(1);
  });

  it("does not look anything up when the link has no code", () => {
    render(<CheckoutModal event={event} tiers={tiers} onClose={() => {}} />);
    expect(API.validatePromoCode).not.toHaveBeenCalled();
  });

  it("stays quiet at the first step when the code is not valid", async () => {
    (API.validatePromoCode as ReturnType<typeof vi.fn>).mockRejectedValue({
      response: { data: { error: "That code has expired." } },
    });
    render(<CheckoutModal event={event} tiers={tiers} onClose={() => {}} initialPromo="OLDCODE" />);
    await waitFor(() => expect(API.validatePromoCode).toHaveBeenCalled());
    expect(screen.queryByText(/That code has expired/)).not.toBeInTheDocument();
  });
});
