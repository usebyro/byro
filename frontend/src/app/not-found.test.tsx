import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import NotFound, { metadata } from "./not-found";

describe("not-found page", () => {
  it("shows only the not-found message and the two links", () => {
    render(<NotFound />);
    expect(screen.getByRole("heading", { name: "404" })).toBeInTheDocument();
    expect(screen.getByText(/couldn.t find that page/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Browse events" })).toHaveAttribute("href", "/discover");
    expect(screen.getByRole("link", { name: "Back to home" })).toHaveAttribute("href", "/");
  });

  it("has no ticket card, price, category or ticket button", () => {
    const { container } = render(<NotFound />);
    const text = container.textContent || "";
    expect(text).not.toMatch(/get tickets/i);
    expect(text).not.toMatch(/₦/);
    expect(text).not.toMatch(/from/i);
    expect(text).not.toMatch(/concerts/i);
    expect(text).not.toMatch(/off the grid/i);
    expect(text).not.toMatch(/has ended/i);
  });

  it("makes Browse events the primary action", () => {
    render(<NotFound />);
    expect(screen.getByRole("link", { name: "Browse events" }).className).toContain("bg-blue-600");
    expect(screen.getByRole("link", { name: "Back to home" }).className).not.toContain("bg-blue-600");
  });

  it("stays out of search results", () => {
    expect(metadata.robots).toEqual({ index: false, follow: false });
  });
});
