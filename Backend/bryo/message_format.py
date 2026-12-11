"""
The small formatting an organiser can use in a message to their community.

    **bold**        _italic_        [link text](https://example.com)        - a bullet (one per line)

Anything else is plain text. Nothing the organiser types is ever treated as HTML: it is escaped first, and
only the markers above become tags. Links must start with http:// or https://.
This is the older way: the composer now uses the rich-text editor and sends HTML (see message_html.py). It stays
so messages written with these markers, and plain text, keep looking right.
"""
import re
from html import escape

_LINK = re.compile(r'\[([^\[\]\n]+)\]\((https?://[^\s()]+)\)')
_BOLD = re.compile(r'\*\*([^\n]+?)\*\*')
_ITALIC = re.compile(r'(?<![\w_])_([^_\n]+?)_(?![\w_])')
_STASH = re.compile(r'\x00(\d+)\x00')
_BULLET = re.compile(r'^\s*-\s+(.*\S)\s*$')


def blocks(body):
    """The message as [('p', text), ('ul', [item, ...]), ...]. Blank lines separate paragraphs."""
    out = []
    for para in str(body or '').replace('\r\n', '\n').replace('\r', '\n').split('\n\n'):
        text_lines, items = [], []

        def flush_text():
            if text_lines:
                out.append(('p', '\n'.join(text_lines)))
                text_lines.clear()

        def flush_items():
            if items:
                out.append(('ul', list(items)))
                items.clear()

        for line in para.split('\n'):
            m = _BULLET.match(line)
            if m:
                flush_text()
                items.append(m.group(1))
            elif line.strip():
                flush_items()
                text_lines.append(line.strip())
        flush_text()
        flush_items()
    return out


def inline_html(text, link_style=''):
    """One line of text as safe HTML: escaped, then bold, italic and links turned into tags."""
    text = str(text or '').replace('\x00', '')
    links = []

    def stash(m):
        links.append((m.group(1), m.group(2)))
        return f'\x00{len(links) - 1}\x00'

    text = escape(_LINK.sub(stash, text))
    text = _BOLD.sub(r'<strong>\1</strong>', text)
    text = _ITALIC.sub(r'<em>\1</em>', text)

    def restore(m):
        label, url = links[int(m.group(1))]
        style = f' style="{link_style}"' if link_style else ''
        return f'<a href="{escape(url)}"{style}>{escape(label)}</a>'

    return _STASH.sub(restore, text)


def inline_text(text):
    """The same line for the plain-text version of the email: markers removed, links spelled out."""
    text = str(text or '')
    text = _LINK.sub(lambda m: f'{m.group(1)} ({m.group(2)})', text)
    text = _BOLD.sub(r'\1', text)
    return _ITALIC.sub(r'\1', text)


def to_text(body):
    parts = []
    for kind, value in blocks(body):
        if kind == 'ul':
            parts.append('\n'.join(f'- {inline_text(i)}' for i in value))
        else:
            parts.append(inline_text(value))
    return '\n\n'.join(parts)
