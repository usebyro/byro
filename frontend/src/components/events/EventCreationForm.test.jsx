import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import EventCreationForm from "./EventCreationForm";
import API from "../../services/api";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn(), back: vi.fn() }) }));
vi.mock("react-redux", () => ({ useSelector: () => ({ token: "t" }) }));
vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));
vi.mock("@/lib/analytics", () => ({ trackCreateEvent: vi.fn() }));
vi.mock("@/lib/useFeeInfo", () => ({ default: () => ({}) }));
vi.mock("./RichTextEditor", () => ({ default: () => null }));
vi.mock("./CoverCropModal", () => ({ default: () => null }));
vi.mock("../../services/api", () => ({
  default: {
    setAuthToken: vi.fn(), getFormQuestions: vi.fn(), getEventTiers: vi.fn(() => Promise.resolve([])),
    updateEvent: vi.fn(() => Promise.resolve({ id: 1, slug: "talk" })), saveFormQuestions: vi.fn(() => Promise.resolve([])),
  },
}));

const LINK = "https://meet.example.com/a";
const event = (over = {}) => ({
  id: 1, slug: "talk", name: "Talk", day: "2099-01-01", time_from: "18:00:00", time_to: "20:00:00", location: "",
  virtual_link: LINK, address_private: false, visibility: "public", category: "conference", is_draft: false, tiers: [], ...over,
});
const open = (e, questions = []) => {
  API.getFormQuestions.mockResolvedValue(questions);
  render(<EventCreationForm editSlug="talk" initialData={e} />);
};
/** Presses a section's header when its contents aren't on screen yet. */
const show = async (title, isOpen) => {
  if (!isOpen()) await userEvent.click(screen.getAllByRole("button", { name: title })[0]);
};
const save = () => userEvent.click(screen.getAllByRole("button", { name: /^(Save changes|Save|Update event)$/ })[0]);
const sent = async () => {
  await waitFor(() => expect(API.updateEvent).toHaveBeenCalled());
  return Object.fromEntries(API.updateEvent.mock.calls[0][1].entries());
};

beforeEach(() => vi.clearAllMocks());

describe("event form: online link", () => {
  it("can be kept for people who get a ticket", async () => {
    open(event());
    await show(/Date & location/, () => screen.queryByLabelText(/Share the link after/));
    await userEvent.click(screen.getByLabelText(/Share the link after guests get a ticket/));
    await save();
    expect(await sent()).toMatchObject({ address_private: "true", virtual_link: LINK, location: "" });
  });

  it("is cleared when the event becomes in person", async () => {
    open(event({ location: "Yaba" }));
    await show(/Date & location/, () => screen.queryByRole("button", { name: /^In person$/i }) || screen.queryByRole("radio", { name: /^In person$/i }));
    await userEvent.click(screen.getByText(/^In person$/i));
    await save();
    expect(await sent()).toMatchObject({ virtual_link: "", location: "Yaba" });
  });
});

describe("event form: checkbox questions", () => {
  it("opens a saved one as Checkboxes, and saves a changed type", async () => {
    open(event(), [{ id: 5, question: "Which days?", question_type: "checkbox", options: ["Fri", "Sat"], required: false }]);
    await waitFor(() => expect(API.getFormQuestions).toHaveBeenCalled());
    await show(/Questions for attendees/, () => screen.queryByRole("button", { name: "Checkboxes" }));
    expect(await screen.findByRole("button", { name: "Checkboxes" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("Attendees can tick more than one.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Multiple choice" }));
    await save();
    await waitFor(() => expect(API.saveFormQuestions).toHaveBeenCalledWith("talk", [expect.objectContaining({ id: 5, question_type: "radio", options: ["Fri", "Sat"] })]));
  });
});
