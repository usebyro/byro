"""
Messages written in the rich-text editor (the one used for event descriptions) arrive as HTML.

HTML typed by a person is never trusted. `tokens()` keeps only the tags the editor can make, with no
attributes except a link's address (which must be http or https), and balances them. Everything that
leaves this module is built from those tokens and escaped, so a message cannot carry a script, a style,
an event handler or a hidden element into an email.

Older messages are plain text (or use the **bold** markers in message_format.py); `looks_like_html` tells them apart.
"""
import re
from html import escape
from html.parser import HTMLParser

BLOCKS = {'p', 'h2', 'h3', 'ul', 'ol', 'li', 'blockquote'}
INLINE = {'strong', 'em', 'a'}
VOID = {'br', 'hr'}
ALIASES = {'b': 'strong', 'i': 'em', 'h1': 'h2', 'h4': 'h3', 'h5': 'h3', 'h6': 'h3'}
DROP_WITH_CONTENT = {'script', 'style', 'iframe', 'object', 'embed', 'noscript', 'template', 'svg', 'math',
                     'head', 'title', 'textarea', 'select', 'button', 'form', 'input'}
_LOOKS_LIKE_HTML = re.compile(r'^\s*<(p|h[1-6]|ul|ol|blockquote|hr)(\s|>|/)', re.IGNORECASE)
_SAFE_URL = re.compile(r'^https?://[^\s<>"\']+$', re.IGNORECASE)


def looks_like_html(body):
    return bool(_LOOKS_LIKE_HTML.match(str(body or '')))


class _Tokenizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []          # ('start', tag, attrs) | ('end', tag) | ('text', s)
        self.stack = []
        self.dropping = 0      # depth inside a tag whose content is thrown away
        self.auto_p = False    # a paragraph opened around loose top-level text

    def _close_auto_p(self):
        if self.auto_p:
            self.auto_p = False
            self._pop_to('p')

    def _pop_to(self, tag):
        if tag not in self.stack:
            return
        while self.stack:
            top = self.stack.pop()
            self.out.append(('end', top))
            if top == tag:
                break

    def handle_starttag(self, tag, attrs):
        tag = ALIASES.get(tag, tag)
        if tag in DROP_WITH_CONTENT:
            self.dropping += 1
            return
        if self.dropping:
            return
        if tag in VOID:
            self._close_auto_p() if tag == 'hr' else None
            self.out.append(('start', tag, {}))
            return
        if tag in BLOCKS:
            self._close_auto_p()
            self.stack.append(tag)
            self.out.append(('start', tag, {}))
        elif tag in INLINE:
            clean = {}
            if tag == 'a':
                href = dict(attrs).get('href') or ''
                href = href.strip()
                if _SAFE_URL.match(href):
                    clean['href'] = href
            self.stack.append(tag)
            self.out.append(('start', tag, clean))

    def handle_startendtag(self, tag, attrs):
        if ALIASES.get(tag, tag) in VOID:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag = ALIASES.get(tag, tag)
        if tag in DROP_WITH_CONTENT:
            self.dropping = max(0, self.dropping - 1)
            return
        if self.dropping or tag in VOID:
            return
        if tag in BLOCKS or tag in INLINE:
            self._pop_to(tag)

    def handle_data(self, data):
        if self.dropping or not data:
            return
        if not self.stack and data.strip():
            self.stack.append('p')
            self.auto_p = True
            self.out.append(('start', 'p', {}))
        if self.stack or data.strip():
            self.out.append(('text', data))

    def close(self):
        super().close()
        while self.stack:
            self.out.append(('end', self.stack.pop()))


def _drop_empty_paragraphs(tokens):
    """The editor writes <p></p> for a spare Enter; in an email that would be a big gap."""
    out = []
    for tok in tokens:
        if tok[0] == 'end' and tok[1] == 'p' and out and out[-1][:2] == ('start', 'p'):
            out.pop()
            continue
        out.append(tok)
    return out


def tokens(html):
    tk = _Tokenizer()
    tk.feed(str(html or ''))
    tk.close()
    return _drop_empty_paragraphs(tk.out)


def _open(tag, attrs):
    if tag == 'a' and attrs.get('href'):
        return f'<a href="{escape(attrs["href"])}">'
    return f'<{tag}>'


def clean(html):
    """The message with only the allowed tags left, ready to store."""
    parts = []
    for tok in tokens(html):
        if tok[0] == 'text':
            parts.append(escape(tok[1], quote=False))
        elif tok[0] == 'start':
            parts.append(f'<{tok[1]}>' if tok[1] in VOID else _open(tok[1], tok[2]))
        else:
            parts.append(f'</{tok[1]}>')
    return ''.join(parts)


def visible_text(html):
    return ''.join(t[1] for t in tokens(html) if t[0] == 'text').strip()


def _styles(ink, body, brand, hairline):
    list_style = f'margin:0 0 20px;padding-left:22px;font-size:16px;line-height:1.6;color:{body};'
    return {
        'p': f'margin:0 0 20px;font-size:16px;line-height:1.6;color:{body};',
        'p_in_li': 'margin:0;',
        'h2': f'margin:0 0 12px;font-size:20px;line-height:1.3;font-weight:800;color:{ink};',
        'h3': f'margin:0 0 10px;font-size:17px;line-height:1.3;font-weight:800;color:{ink};',
        'ul': list_style, 'ol': list_style,
        'li': 'margin:0 0 6px;',
        'blockquote': f'margin:0 0 20px;padding-left:14px;border-left:3px solid {hairline};font-size:16px;line-height:1.6;color:{body};',
        'a': f'color:{brand};text-decoration:underline;',
        'hr': f'border:0;border-top:1px solid {hairline};margin:24px 0;',
    }


def to_email_html(html, ink, body, brand, hairline, merge=lambda s: s):
    """Inline-styled HTML for the email (mail apps ignore stylesheets). `merge` fills in {{name}} in the text."""
    st = _styles(ink, body, brand, hairline)
    parts, in_li = [], 0
    for tok in tokens(html):
        kind = tok[0]
        if kind == 'text':
            parts.append(escape(merge(tok[1]), quote=False))
        elif kind == 'start':
            tag, attrs = tok[1], tok[2]
            if tag == 'br':
                parts.append('<br>')
            elif tag == 'hr':
                parts.append(f'<hr style="{st["hr"]}">')
            elif tag == 'a':
                href = attrs.get('href')
                parts.append(f'<a href="{escape(href)}" style="{st["a"]}">' if href else '<span>')
            elif tag in ('strong', 'em'):
                parts.append(f'<{tag}>')
            else:
                if tag == 'li':
                    in_li += 1
                style = st['p_in_li'] if (tag == 'p' and in_li) else st[tag]
                parts.append(f'<{tag} style="{style}">')
        else:
            tag = tok[1]
            if tag == 'a':
                # An address that was thrown away leaves a <span>; close whichever was opened.
                parts.append('</a>' if _last_open_was_link(parts) else '</span>')
            else:
                if tag == 'li':
                    in_li -= 1
                parts.append(f'</{tag}>')
    return ''.join(parts)


def _last_open_was_link(parts):
    for p in reversed(parts):
        if p.startswith('<a '):
            return True
        if p == '<span>':
            return False
    return True


def to_text(html, merge=lambda s: s):
    """The plain-text version: paragraphs, "- " and "1." lists, links spelled out."""
    out, lists, link, in_li = [], [], None, 0
    for tok in tokens(html):
        kind = tok[0]
        if kind == 'text':
            text = merge(tok[1])
            if link is not None:
                link['text'] += text
            else:
                out.append(text)
        elif kind == 'start':
            tag, attrs = tok[1], tok[2]
            if tag == 'br':
                out.append('\n')
            elif tag == 'hr':
                out.append('\n\n---\n\n')
            elif tag in ('ul', 'ol'):
                lists.append([tag, 0])
            elif tag == 'li':
                in_li += 1
                lists[-1][1] += 1 if lists else 0
                marker = '- ' if not lists or lists[-1][0] == 'ul' else f'{lists[-1][1]}. '
                out.append('\n' + '  ' * max(0, len(lists) - 1) + marker)
            elif tag == 'a':
                link = {'href': attrs.get('href'), 'text': ''}
        else:
            tag = tok[1]
            if tag == 'li':
                in_li = max(0, in_li - 1)
            elif tag in ('p', 'h2', 'h3', 'blockquote'):
                out.append('' if in_li else '\n\n')
            elif tag in ('ul', 'ol'):
                if lists:
                    lists.pop()
                out.append('\n\n' if not lists else '')
            elif tag == 'a' and link is not None:
                label, href = link['text'], link['href']
                out.append(label if not href or label.strip() == href else f'{label} ({href})')
                link = None
    text = ''.join(out)
    text = re.sub(r'[ \t]+\n', '\n', text)
    return re.sub(r'\n{3,}', '\n\n', text).strip()
