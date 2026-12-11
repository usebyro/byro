/**
 * The formatting an organiser can use in a message: **bold**, _italic_, [text](https://link) and "- " bullets.
 * Anything else is plain text, and nothing typed is ever treated as HTML.
 * The same rules are in Backend/bryo/message_format.py, which builds the email people receive.
 */
const LINK = /\[([^\[\]\n]+)\]\((https?:\/\/[^\s()]+)\)/g;
const BOLD = /\*\*([^\n]+?)\*\*/g;
const ITALIC = /(^|[^\w_])_([^_\n]+?)_(?![\w_])/g;
const BULLET = /^\s*-\s+(.*\S)\s*$/;

/** The message as [{ kind: "p", text }, { kind: "ul", items }, ...]. Blank lines separate paragraphs. */
export function messageBlocks(body) {
  const out = [];
  String(body || "").replace(/\r\n?/g, "\n").split("\n\n").forEach((para) => {
    let lines = [];
    let items = [];
    const flushLines = () => { if (lines.length) out.push({ kind: "p", text: lines.join("\n") }); lines = []; };
    const flushItems = () => { if (items.length) out.push({ kind: "ul", items }); items = []; };
    para.split("\n").forEach((line) => {
      const m = BULLET.exec(line);
      if (m) { flushLines(); items.push(m[1]); }
      else if (line.trim()) { flushItems(); lines.push(line.trim()); }
    });
    flushLines();
    flushItems();
  });
  return out;
}

function emphasis(text, key) {
  const nodes = [];
  text.split(BOLD).forEach((part, i) => {
    if (i % 2 === 1) { nodes.push(<strong key={`${key}b${i}`}>{part}</strong>); return; }
    let last = 0;
    for (const m of part.matchAll(ITALIC)) {
      const start = m.index + m[1].length;
      if (start > last) nodes.push(part.slice(last, start));
      nodes.push(<em key={`${key}i${i}-${m.index}`}>{m[2]}</em>);
      last = m.index + m[0].length;
    }
    if (last < part.length) nodes.push(part.slice(last));
  });
  return nodes;
}

/** One line of text as React nodes. */
export function renderInline(text, key = "") {
  const nodes = [];
  let last = 0;
  for (const m of String(text).matchAll(LINK)) {
    if (m.index > last) nodes.push(...emphasis(text.slice(last, m.index), `${key}${last}`));
    nodes.push(
      <a key={`${key}l${m.index}`} href={m[2]} target="_blank" rel="noopener noreferrer" className="font-semibold text-brand underline">
        {m[1]}
      </a>,
    );
    last = m.index + m[0].length;
  }
  if (last < text.length) nodes.push(...emphasis(text.slice(last), `${key}${last}`));
  return nodes;
}

/** The whole message, as it will look in the email. */
export default function FormattedMessage({ body }) {
  return messageBlocks(body).map((block, i) =>
    block.kind === "ul" ? (
      <ul key={i} className="m-0 list-disc space-y-1 pl-5">
        {block.items.map((item, j) => <li key={j}>{renderInline(item, `${i}-${j}-`)}</li>)}
      </ul>
    ) : (
      <p key={i} className="m-0 break-words">
        {block.text.split("\n").flatMap((line, j) => [j > 0 && <br key={`br${j}`} />, ...renderInline(line, `${i}-${j}-`)])}
      </p>
    ),
  );
}

/* Text edits for the formatting buttons. Each takes the message and the selection and returns the new
   message with where the selection should be afterwards. */
export function wrapSelection(text, start, end, mark, placeholder) {
  const chosen = text.slice(start, end) || placeholder;
  return {
    text: text.slice(0, start) + mark + chosen + mark + text.slice(end),
    from: start + mark.length,
    to: start + mark.length + chosen.length,
  };
}

export function addLink(text, start, end) {
  const label = text.slice(start, end) || "link text";
  const urlStart = start + label.length + 3; // after "[label]("
  return { text: `${text.slice(0, start)}[${label}](https://)${text.slice(end)}`, from: urlStart, to: urlStart + "https://".length };
}

/** Puts "- " on every line the selection touches, or takes it off when they all have it already. */
export function toggleBullets(text, start, end) {
  const lineStart = start === 0 ? 0 : text.lastIndexOf("\n", start - 1) + 1;
  const nl = text.indexOf("\n", end);
  const lineEnd = nl === -1 ? text.length : nl;
  const lines = text.slice(lineStart, lineEnd).split("\n");
  const marked = lines.every((l) => /^\s*-\s/.test(l));
  const next = lines.every((l) => !l.trim())
    ? "- "
    : lines.map((l) => (marked ? l.replace(/^\s*-\s+/, "") : l.trim() ? `- ${l}` : l)).join("\n");
  const caret = lineStart + next.length;
  return { text: text.slice(0, lineStart) + next + text.slice(lineEnd), from: next === "- " ? caret : lineStart, to: caret };
}
