import { renderToStaticMarkup } from "react-dom/server";
import { expect, it, vi } from "vitest";
import { FAQS } from "@/lib/faqs";
import FAQPage from "./page";

vi.mock("@/components/Navbar", () => ({ default: () => null }));
vi.mock("@/components/Footer", () => ({ default: () => null }));

it("puts every answer in the HTML, even while closed", () => {
  const el = document.createElement("div");
  el.innerHTML = renderToStaticMarkup(<FAQPage />);
  for (const { a } of FAQS) expect(el.textContent).toContain(a);
});
