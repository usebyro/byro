/**
 * Helpers for messages written in the rich-text editor (the one used for event descriptions).
 * The server cleans the message again before it is saved and sent (Backend/bryo/message_html.py); this keeps
 * the preview honest and the length count right.
 */
const ALLOWED = new Set(["P", "BR", "STRONG", "EM", "H2", "H3", "UL", "OL", "LI", "HR", "A", "BLOCKQUOTE"]);
const DROPPED = new Set(["SCRIPT", "STYLE", "IFRAME", "OBJECT", "EMBED", "NOSCRIPT", "TEMPLATE", "SVG", "MATH", "FORM", "INPUT", "BUTTON", "TEXTAREA", "SELECT"]);
const ALIAS = { B: "STRONG", I: "EM", H1: "H2", H4: "H3", H5: "H3", H6: "H3" };
const SAFE_URL = /^https?:\/\/[^\s<>"']+$/i;

function cleanNode(node, doc) {
  const out = doc.createDocumentFragment();
  node.childNodes.forEach((child) => {
    if (child.nodeType === 3) { out.appendChild(doc.createTextNode(child.nodeValue)); return; }
    if (child.nodeType !== 1) return;
    const name = ALIAS[child.tagName] || child.tagName;
    if (DROPPED.has(name)) return;
    if (!ALLOWED.has(name)) { out.appendChild(cleanNode(child, doc)); return; }  // unknown tag: keep its words
    const el = doc.createElement(name.toLowerCase());
    if (name === "A") {
      const href = (child.getAttribute("href") || "").trim();
      if (SAFE_URL.test(href)) {
        el.setAttribute("href", href);
        el.setAttribute("target", "_blank");
        el.setAttribute("rel", "noopener noreferrer");
      }
    }
    el.appendChild(cleanNode(child, doc));
    out.appendChild(el);
  });
  return out;
}

/** The message's HTML with only the tags the editor can make, for showing in the preview. */
export function sanitizeMessageHtml(html) {
  if (typeof DOMParser === "undefined") return "";
  const doc = new DOMParser().parseFromString(String(html || ""), "text/html");
  const holder = doc.createElement("div");
  holder.appendChild(cleanNode(doc.body, doc));
  return holder.innerHTML;
}

/** The words in a message, without the tags. Used for the 5,000 character limit and to tell when it is empty. */
export function messageText(html) {
  if (typeof DOMParser === "undefined") return String(html || "").replace(/<[^>]*>/g, " ").trim();
  const doc = new DOMParser().parseFromString(String(html || ""), "text/html");
  return (doc.body.textContent || "").trim();
}
