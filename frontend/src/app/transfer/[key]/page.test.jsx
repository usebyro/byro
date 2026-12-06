import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({ useParams: () => ({ key: "abc-123" }) }));
vi.mock("@/services/api", () => ({ default: { getTransfer: vi.fn(), acceptTransfer: vi.fn() } }));

import API from "@/services/api";
import TransferPage from "./page";

const transfer = (over = {}) => ({
  event_name: "Lagos Run Club 5K",
  date: "Sat 20 Dec",
  time: "7:00 AM",
  location: "Lekki",
  tier_name: "General admission",
  from_name: "Ada",
  to_name: "Bola",
  accepted: false,
  can_accept: true,
  message: "",
  ...over,
});

describe("accept a transferred ticket", () => {
  beforeEach(() => vi.clearAllMocks());

  it("shows who it is from and the event, then accepts", async () => {
    API.getTransfer.mockResolvedValue(transfer());
    API.acceptTransfer.mockResolvedValue({ ticket_url: "https://usebyro.com/ticket/t-1" });
    render(<TransferPage />);

    expect(await screen.findByRole("heading", { name: "Ada is giving you a ticket." })).toBeInTheDocument();
    expect(screen.getByText("Lagos Run Club 5K")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Accept ticket" }));
    expect(API.acceptTransfer).toHaveBeenCalledWith("abc-123");
    expect(await screen.findByRole("heading", { name: "The ticket is yours." })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View your ticket" })).toHaveAttribute("href", "/ticket/t-1");
  });

  it("offers no Accept button when the link can't be used", async () => {
    API.getTransfer.mockResolvedValue(
      transfer({ can_accept: false, message: "This transfer link is no longer valid. Ask the sender for a new one." }),
    );
    render(<TransferPage />);
    expect(await screen.findByText(/no longer valid/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept ticket" })).not.toBeInTheDocument();
  });

  it("says so when the transfer doesn't exist", async () => {
    API.getTransfer.mockRejectedValue(new Error("not found"));
    render(<TransferPage />);
    expect(await screen.findByText(/couldn.t find this transfer/i)).toBeInTheDocument();
  });

  it("shows the error and keeps the button when accepting fails", async () => {
    API.getTransfer.mockResolvedValue(transfer());
    API.acceptTransfer.mockRejectedValue(new Error("This ticket has already been used to get in, so it can't be transferred."));
    render(<TransferPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Accept ticket" }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("already been used"));
    expect(screen.getByRole("button", { name: "Accept ticket" })).toBeEnabled();
  });
});
