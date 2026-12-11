"use client";

import { useEditor, EditorContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import { useEffect, useState } from "react";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  TextBoldIcon,
  TextItalicIcon,
  Heading02Icon,
  Heading03Icon,
  ListViewIcon,
  LeftToRightListNumberIcon,
  MinusSignIcon,
  Link01Icon,
  Unlink01Icon,
} from "@hugeicons/core-free-icons";

const ToolbarButton = ({ onClick, active, title, children }) => (
  <button
    type="button"
    onMouseDown={(e) => {
      e.preventDefault();
      onClick();
    }}
    title={title}
    className={`p-1.5 rounded-lg transition-colors ${
      active
        ? "bg-blue-100 text-blue-700"
        : "text-gray-500 hover:bg-gray-100 hover:text-gray-800"
    }`}
  >
    {children}
  </button>
);

// Make what was typed into an address people can open: https:// added when missing, nothing but http(s) allowed.
export function toLinkHref(input) {
  const raw = String(input || "").trim();
  if (!raw) return "";
  const withScheme = /^[a-z][a-z0-9+.-]*:/i.test(raw) ? raw : `https://${raw.replace(/^\/\//, "")}`;
  return /^https?:\/\/[^\s<>"']+$/i.test(withScheme) ? withScheme : "";
}

/**
 * `links` adds a Link button (the event description keeps working without it), and `onEditor` hands the
 * editor to the page, for things like inserting {{name}} where the cursor is.
 */
export default function RichTextEditor({ value, onChange, placeholder = "Tell attendees what to expect...", links = false, onEditor }) {
  const [linkOpen, setLinkOpen] = useState(false);
  const [linkUrl, setLinkUrl] = useState("");
  const [linkError, setLinkError] = useState("");
  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        heading: { levels: [2, 3] },
        ...(links ? { link: { openOnClick: false, autolink: false, protocols: ["http", "https"] } } : {}),
      }),
      Placeholder.configure({ placeholder }),
    ],
    content: value || "",
    editorProps: {
      attributes: {
        class:
          "min-h-[120px] px-4 py-3 text-sm text-gray-900 focus:outline-none prose prose-sm max-w-none prose-headings:font-bold prose-headings:text-gray-900 prose-p:text-gray-700 prose-ul:text-gray-700 prose-ol:text-gray-700",
      },
    },
    onUpdate({ editor }) {
      const html = editor.isEmpty ? "" : editor.getHTML();
      onChange(html);
    },
  });

  useEffect(() => {
    if (onEditor) onEditor(editor);
  }, [editor, onEditor]);

  const startLink = () => {
    if (editor.isActive("link")) {
      editor.chain().focus().extendMarkRange("link").unsetLink().run();
      return;
    }
    setLinkUrl("");
    setLinkError("");
    setLinkOpen(true);
  };
  const applyLink = () => {
    const href = toLinkHref(linkUrl);
    if (!href) {
      setLinkError("Enter a web address, like example.com");
      return;
    }
    const chain = editor.chain().focus();
    if (editor.state.selection.empty && !editor.isActive("link")) {
      chain.insertContent({ type: "text", text: href, marks: [{ type: "link", attrs: { href } }] }).run();
    } else {
      chain.extendMarkRange("link").setLink({ href }).run();
    }
    setLinkOpen(false);
  };

  // Sync value when editing (pre-fill from initialData)
  useEffect(() => {
    if (!editor) return;
    if (value && editor.isEmpty) {
      editor.commands.setContent(value);
    }
  }, [value, editor]);

  if (!editor) return null;

  return (
    <div className="border border-gray-200 rounded-xl overflow-hidden focus-within:ring-2 focus-within:ring-blue-500 focus-within:border-transparent">
      <div className="flex items-center gap-0.5 px-2 py-1.5 border-b border-gray-100 bg-gray-50/60 flex-wrap">
        <ToolbarButton
          onClick={() => editor.chain().focus().toggleBold().run()}
          active={editor.isActive("bold")}
          title="Bold"
        >
          <HugeiconsIcon icon={TextBoldIcon} size={14} color="currentColor" />
        </ToolbarButton>
        <ToolbarButton
          onClick={() => editor.chain().focus().toggleItalic().run()}
          active={editor.isActive("italic")}
          title="Italic"
        >
          <HugeiconsIcon icon={TextItalicIcon} size={14} color="currentColor" />
        </ToolbarButton>

        <div className="w-px h-4 bg-gray-200 mx-1" />

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleHeading({ level: 2 }).run()}
          active={editor.isActive("heading", { level: 2 })}
          title="Heading"
        >
          <HugeiconsIcon icon={Heading02Icon} size={14} color="currentColor" />
        </ToolbarButton>
        <ToolbarButton
          onClick={() => editor.chain().focus().toggleHeading({ level: 3 }).run()}
          active={editor.isActive("heading", { level: 3 })}
          title="Subheading"
        >
          <HugeiconsIcon icon={Heading03Icon} size={14} color="currentColor" />
        </ToolbarButton>

        <div className="w-px h-4 bg-gray-200 mx-1" />

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleBulletList().run()}
          active={editor.isActive("bulletList")}
          title="Bullet list"
        >
          <HugeiconsIcon icon={ListViewIcon} size={14} color="currentColor" />
        </ToolbarButton>
        <ToolbarButton
          onClick={() => editor.chain().focus().toggleOrderedList().run()}
          active={editor.isActive("orderedList")}
          title="Numbered list"
        >
          <HugeiconsIcon icon={LeftToRightListNumberIcon} size={14} color="currentColor" />
        </ToolbarButton>

        <div className="w-px h-4 bg-gray-200 mx-1" />

        <ToolbarButton
          onClick={() => editor.chain().focus().setHorizontalRule().run()}
          active={false}
          title="Divider"
        >
          <HugeiconsIcon icon={MinusSignIcon} size={14} color="currentColor" />
        </ToolbarButton>

        {links && (
          <>
            <div className="w-px h-4 bg-gray-200 mx-1" />
            <ToolbarButton
              onClick={startLink}
              active={editor.isActive("link") || linkOpen}
              title={editor.isActive("link") ? "Remove link" : "Add a link"}
            >
              <HugeiconsIcon icon={editor.isActive("link") ? Unlink01Icon : Link01Icon} size={14} color="currentColor" />
            </ToolbarButton>
          </>
        )}
      </div>

      {links && linkOpen && (
        <div className="flex flex-wrap items-center gap-2 border-b border-gray-100 bg-gray-50/60 px-3 py-2">
          <label htmlFor="editor-link-url" className="sr-only">Web address</label>
          <input
            id="editor-link-url"
            autoFocus
            value={linkUrl}
            onChange={(e) => { setLinkUrl(e.target.value); if (linkError) setLinkError(""); }}
            onKeyDown={(e) => {
              if (e.key === "Enter") { e.preventDefault(); applyLink(); }
              if (e.key === "Escape") { e.preventDefault(); setLinkOpen(false); editor.commands.focus(); }
            }}
            placeholder="Paste a web address"
            inputMode="url"
            autoComplete="off"
            className="h-9 min-w-0 grow rounded-lg border border-gray-200 bg-white px-2.5 text-sm text-gray-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
          />
          <button type="button" onClick={applyLink} className="h-9 rounded-lg bg-blue-600 px-3 text-sm font-semibold text-white hover:bg-blue-700">
            Add link
          </button>
          <button type="button" onClick={() => { setLinkOpen(false); editor.commands.focus(); }} className="h-9 rounded-lg px-2 text-sm font-semibold text-gray-500 hover:text-gray-800">
            Cancel
          </button>
          {linkError && <p role="alert" className="m-0 basis-full text-xs text-red-600">{linkError}</p>}
        </div>
      )}

      <EditorContent editor={editor} />
    </div>
  );
}
