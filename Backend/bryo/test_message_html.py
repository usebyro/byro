from django.test import SimpleTestCase

from . import emails as e
from . import message_html as mh

CARD = {"date": "Sat", "time": "6pm", "location": "Yaba", "url": "https://usebyro.com/discover/x"}


class CleanerTests(SimpleTestCase):

    def test_editor_output_is_kept(self):
        html = '<h2>Agenda</h2><p>Hi <strong>all</strong> and <em>you</em>, see <a href="https://example.com/a?x=1&amp;y=2">this</a>.</p><ul><li><p>one</p></li></ul><hr>'
        out = mh.clean(html)
        for piece in ("<h2>Agenda</h2>", "<strong>all</strong>", "<em>you</em>", "<ul><li><p>one</p></li></ul>", "<hr>"):
            self.assertIn(piece, out)
        self.assertIn('href="https://example.com/a?x=1&amp;y=2"', out)

    def test_scripts_styles_handlers_and_odd_tags_are_removed(self):
        out = mh.clean('<p onclick="x()" style="color:red">Hi<script>alert(1)</script><img src=x onerror=alert(1)><style>p{}</style></p>'
                       '<iframe src="https://evil"></iframe><div class="a">loose</div><svg><circle/></svg>')
        for bad in ("<script", "alert", "onclick", "style", "<img", "onerror", "<iframe", "<div", "<svg", "evil"):
            self.assertNotIn(bad, out)
        self.assertIn("<p>Hi</p>", out)
        self.assertIn("loose", out)

    def test_only_http_and_https_links_survive(self):
        for url in ("javascript:alert(1)", "data:text/html,x", "vbscript:x", "//evil.com", "mailto:a@b.c", " javascript:x"):
            out = mh.clean(f'<p><a href="{url}">x</a></p>')
            self.assertNotIn("href", out, url)
            self.assertIn("x", out)
        self.assertIn('href="https://ok.com"', mh.clean('<p><a href="https://ok.com" onclick="z" target="_blank">x</a></p>'))
        self.assertNotIn("onclick", mh.clean('<a href="https://ok.com" onclick="z">x</a>'))

    def test_quotes_cannot_break_out_of_an_address(self):
        out = mh.clean('<p><a href="https://a.com/&quot; onmouseover=&quot;z">x</a></p>')
        self.assertNotIn('onmouseover="', out)

    def test_broken_nesting_is_balanced_and_empty_paragraphs_dropped(self):
        out = mh.clean("<p>one<strong>two<p></p><p>three")
        self.assertEqual(out.count("<p>"), out.count("</p>"))
        self.assertEqual(out.count("<strong>"), out.count("</strong>"))
        self.assertNotIn("<p></p>", out)

    def test_b_and_i_become_strong_and_em(self):
        self.assertIn("<strong>x</strong>", mh.clean("<p><b>x</b></p>"))
        self.assertIn("<em>x</em>", mh.clean("<p><i>x</i></p>"))

    def test_how_old_and_new_messages_are_told_apart(self):
        self.assertTrue(mh.looks_like_html("<p>Hi</p>"))
        self.assertTrue(mh.looks_like_html("  <h2>x</h2>"))
        self.assertFalse(mh.looks_like_html("Hello <b>world</b>"))
        self.assertFalse(mh.looks_like_html("**Bold** text\n\n- a"))
        self.assertFalse(mh.looks_like_html(""))


class EmailTests(SimpleTestCase):

    def mail(self, body, kind="announce", name="Ada Obi", **kw):
        return e.organizer_message_email(name, "GDGoC", kind, "Hi {{name}}", body, **kw)

    def test_the_email_has_styled_formatting(self):
        mail = self.mail('<h2>News</h2><p>Hello <strong>{{name}}</strong>, <em>see</em> <a href="https://example.com">this</a>.</p>'
                         '<ul><li><p>one</p></li><li><p>two</p></li></ul><ol><li><p>first</p></li></ol><hr>')
        h = mail["html"]
        self.assertIn(">News</h2>", h)
        self.assertIn("<strong>Ada</strong>", h)
        self.assertIn("<em>see</em>", h)
        self.assertIn('<a href="https://example.com" style="color:', h)
        self.assertEqual(h.count("<li "), 3)
        self.assertIn("<ol ", h)
        self.assertIn("<hr ", h)
        self.assertNotIn("<script", h)

    def test_the_plain_text_version_reads_well(self):
        mail = self.mail('<h2>News</h2><p>Hello {{name}}, see <a href="https://example.com">this</a>.</p>'
                         '<ul><li><p>one</p></li><li><p>two</p></li></ul><ol><li><p>first</p></li><li><p>second</p></li></ol>')
        t = mail["text"]
        self.assertIn("News\n\nHello Ada, see this (https://example.com).", t)
        self.assertIn("- one\n- two", t)
        self.assertIn("1. first\n2. second", t)
        self.assertNotIn("<", t)

    def test_a_name_with_markup_cannot_add_markup(self):
        mail = self.mail("<p>Hi {{name}}</p>", name='<script>alert(1)</script> <b>x</b>')
        self.assertNotIn("<script>", mail["html"])
        self.assertIn("&lt;script&gt;", mail["html"])

    def test_hostile_message_html_is_cleaned_at_send_time_too(self):
        mail = self.mail('<p onclick="x()">Hi</p><script>alert(1)</script><p><a href="javascript:alert(1)">go</a></p>')
        for bad in ("<script", "onclick", "javascript:", "alert"):
            self.assertNotIn(bad, mail["html"])
        self.assertIn("go", mail["html"])

    def test_updates_keep_their_badge_footer_and_ticket_button_with_html_messages(self):
        mail = self.mail("<p>Venue changed</p><ul><li><p>new venue</p></li></ul>", kind="update", event=CARD,
                         unfollow_url="https://u/unfollow")
        self.assertIn("Event update", mail["html"])
        self.assertIn("View ticket", mail["html"])
        self.assertNotIn("Get tickets", mail["html"])
        self.assertNotIn("nfollow", mail["html"])

    def test_the_preview_line_is_plain_text_without_tags(self):
        mail = self.mail("<h2>Big news</h2><p>Details inside.</p>")
        self.assertIn("Big news", mail["html"])
        self.assertNotIn("&lt;h2&gt;", mail["html"])

    def test_old_plain_and_marker_messages_still_work(self):
        mail = self.mail("Hello {{name}}\n\n**Bold** and a [link](https://example.com)\n- a\n- b")
        self.assertIn("Hello Ada", mail["html"])
        self.assertIn("<strong>Bold</strong>", mail["html"])
        self.assertIn("- a\n- b", mail["text"])
