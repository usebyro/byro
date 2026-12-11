import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import MessagesPage from "./page";
import API from "@/services/api";

vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock("@/components/admin/ui", () => ({ useConfirm: () => vi.fn(() => Promise.resolve(true)) }));
vi.mock("@/components/brand/EventImage", () => ({ default: () => null }));
vi.mock("@/services/api", () => ({
  default: { getMessages: vi.fn(), getDashboard: vi.fn(), sendMessage: vi.fn(), cancelScheduledMessage: vi.fn() },
}));

// jsdom has no page layout; the editor asks for it when the cursor moves.
Range.prototype.getClientRects = () => [];
Range.prototype.getBoundingClientRect = () => ({ top: 0, left: 0, right: 0, bottom: 0, width: 0, height: 0 });
Element.prototype.getClientRects = () => [];
document.elementFromPoint = () => null;

beforeEach(() => {
  vi.clearAllMocks();
  API.getMessages.mockResolvedValue({ audiences: { followers: 5, members: 2, regulars: 1 }, events: [], sent: [], blocked: false });
  API.getDashboard.mockResolvedValue({});
  API.sendMessage.mockResolvedValue({ id: 1 });
});

const editorEl = () => document.querySelector(".ProseMirror");

describe("messages composer", () => {
  it("uses the rich-text editor, with a link button, and shows the formatting in the preview", async () => {
    const user = userEvent.setup();
    render(<MessagesPage />);
    await waitFor(() => expect(editorEl()).not.toBeNull());
    expect(screen.getByTitle("Bold")).toBeInTheDocument();
    expect(screen.getByTitle("Bullet list")).toBeInTheDocument();

    await user.click(editorEl());
    await user.keyboard("Hello team");
    await waitFor(() => expect(editorEl()).toHaveTextContent("Hello team"));

    await user.click(screen.getByTitle("Bold"));
    await user.keyboard(" big news");
    await waitFor(() => expect(document.querySelector(".ProseMirror strong")).toHaveTextContent("big news"));
    // The preview is the same message, formatted.
    expect(screen.getAllByText("big news").some((el) => el.tagName === "STRONG")).toBe(true);
  });

  it("adds a link from a pasted web address and refuses a bad one", async () => {
    const user = userEvent.setup();
    render(<MessagesPage />);
    await waitFor(() => expect(editorEl()).not.toBeNull());
    await user.click(editorEl());
    await user.click(screen.getByTitle("Add a link"));
    const input = screen.getByLabelText("Web address");
    await user.type(input, "javascript:alert(1){enter}");
    expect(screen.getByRole("alert")).toHaveTextContent("web address");
    await user.clear(input);
    await user.type(input, "example.com{enter}");
    await waitFor(() => expect(document.querySelector(".ProseMirror a")).toHaveAttribute("href", "https://example.com"));
  });

  it("adds the first-name tag where the cursor is", async () => {
    const user = userEvent.setup();
    render(<MessagesPage />);
    await waitFor(() => expect(editorEl()).not.toBeNull());
    await user.click(editorEl());
    await user.keyboard("Hi ");
    await user.click(screen.getByRole("button", { name: "Add first name" }));
    await waitFor(() => expect(editorEl()).toHaveTextContent("Hi {{name}}"));
  });
});
