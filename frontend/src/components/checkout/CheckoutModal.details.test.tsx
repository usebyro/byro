import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import CheckoutModal from "./CheckoutModal";
import API from "@/services/api";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), replace: vi.fn() }) }));
vi.mock("next/script", () => ({ default: () => null }));
vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));
vi.mock("@/lib/analytics", () => ({
  trackAddToCart: vi.fn(), trackBeginCheckout: vi.fn(), trackFreeTicket: vi.fn(), ticketItem: vi.fn(() => ({})),
}));
vi.mock("@/services/api", () => ({
  default: { validatePromoCode: vi.fn(), getFormQuestions: vi.fn(() => Promise.resolve([])), initializePayment: vi.fn() },
}));

const open = (price: number, extra = {}, props = {}) => {
  const event = {
    id: 1, slug: "paint-yap", name: "Paint & Sip", ticket_price: price, category: "other", day: "2099-01-01",
    time_from: "18:00", time_to: "21:00", location: "Lagos", ...extra,
  } as never;
  render(<CheckoutModal event={event} tiers={[{ id: 12, name: "General", price }] as never} initialTierId={12} onClose={() => {}} {...props} />);
};
const next = (name: RegExp) => userEvent.click(screen.getAllByRole("button", { name })[0]);
const noPay = () => expect(screen.getByRole("dialog").textContent).not.toMatch(/\bpay(ing|ments?)?\b/i);

beforeEach(() => vi.clearAllMocks());

describe("checkout: phone number", () => {
  it("is not asked for unless the organiser added it", async () => {
    open(5000);
    await next(/Continue to details/);
    expect(screen.queryByLabelText(/Phone number/)).not.toBeInTheDocument();
  });

  it("is marked optional and can be left empty", async () => {
    open(5000, { collect_phone: true });
    await next(/Continue to details/);
    expect(screen.getByLabelText(/Phone number \(optional\)/)).toBeInTheDocument();
    await userEvent.type(screen.getByPlaceholderText("Amara Okafor"), "Ada Obi");
    await userEvent.type(screen.getByPlaceholderText("amara@email.com"), "ada@example.com");
    await next(/Continue to payment/);
    expect(screen.getByRole("heading", { name: "Review and pay" })).toBeInTheDocument();
  });
});

describe("checkout: a free ticket never mentions paying", () => {
  const walk = async () => {
    expect(screen.getByText(/3 Review/)).toBeInTheDocument();
    noPay();
    await next(/Continue to details/);
    await userEvent.click(screen.getByText("Send ticket to another email?"));
    noPay();
    await userEvent.type(screen.getByPlaceholderText("Amara Okafor"), "Ada Obi");
    for (const box of screen.getAllByPlaceholderText(/email/i)) await userEvent.type(box, "ada@example.com");
    await next(/Review registration/);
    expect(screen.getByRole("heading", { name: "Review and register" })).toBeInTheDocument();
    noPay();
  };

  it("on any step of a free event", async () => {
    open(0);
    await walk();
  });

  it("when a code takes the whole price off", async () => {
    (API.validatePromoCode as ReturnType<typeof vi.fn>).mockResolvedValue({ code: "GUEST", discount_type: "percentage", amount: "100" });
    open(5000, {}, { initialPromo: "GUEST" });
    await waitFor(() => expect(screen.getByText(/Discount \(GUEST\)/)).toBeInTheDocument());
    await walk();
  });

  it("still says Pay for a paid ticket", () => {
    open(5000);
    expect(screen.getByText(/3 Pay/)).toBeInTheDocument();
  });
});

describe("checkout: location on the order card", () => {
  it.each([
    [{ location: "Lagos" }, "Lagos"],
    [{ location: "" }, "Location to be announced"],
    [{ location: "", virtual_link: "https://x.com/i/spaces/abc" }, "Online"],
    [{ location: "", link_hidden: true }, "Online"],
    [{ location: "", address_hidden: true }, "Shared after you get a ticket"],
  ])("%o shows %s", (extra, text) => {
    open(0, extra);
    expect(screen.getByText(text)).toBeInTheDocument();
  });
});
