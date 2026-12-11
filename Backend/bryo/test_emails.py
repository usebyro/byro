"""
The eight transactional emails, checked against the designs: subject lines,
the copy that matters, and the few things that must never leak or break.
"""
import datetime
import io
from decimal import Decimal
from unittest.mock import patch

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from PIL import Image

from . import emails as e
from .models import EventCoHost
from .test_payments import PaymentTestBase, make_event
from .ticket_image import generate_ticket_png

DATE, TIME = "Sun, 11 Oct 2026", "9:00 AM WAT"


class DesignTests(SimpleTestCase):

    def test_every_email_ends_with_the_designed_footer_and_logo(self):
        mails = [
            e.ticket_confirmation_email("Tunde Bello", "Tech Meetup", DATE, TIME, "Cafe One, Yaba", "abc"),
            e.event_reminder_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe One, Yaba"),
            e.organizer_event_reminder_email("Sam", "Tech Meetup", DATE, TIME, 5),
            e.milestone_reached_email("Sam", "Tech Meetup", 50, 50),
            e.event_published_email("Sam", "Tech Meetup", DATE, TIME, "Cafe One", "https://x/e"),
            e.cohost_invite_email("Tech Meetup", "Sam", "https://x/e"),
            e.payout_requested_email("Sam", 200, "GTBank", "0123456789"),
            e.payout_completed_email("Sam", 200, "GTBank", "0123456789"),
        ]
        for mail in mails:
            html = mail["html"]
            self.assertNotIn("Create communities", html)
            self.assertIn("support@usebyro.com", html)
            self.assertIn("logo-email.png", html)
            self.assertTrue(mail["text"].strip())

    def test_ticket_email(self):
        m = e.ticket_confirmation_email(
            "Tunde Bello", "Tech Meetup", DATE, TIME, "Cafe One, Yaba", "tid-1",
            tier_label="General admission × 1", bought_by="Adaeze Okafor",
        )
        self.assertEqual(m["subject"], "You're going to Tech Meetup")
        # the badge is stored as "Your ticket" and shown in capitals by the email's own styling
        for text in ("Your ticket", "You&#8217;re going, Tunde", "It&#8217;s just for you", "Your ticket is attached to this email. Show it at entry.",
                     "View ticket", "Add to calendar", "General admission × 1", "Ticket bought for you by Adaeze Okafor.",
                     "/api/tickets/tid-1/calendar/",
                     "a ticket for Tech Meetup was issued in your name"):
            self.assertIn(text, m["html"])
        self.assertIn("Your ticket is attached.", m["html"])  # inbox preview line

    def test_ticket_email_only_says_bought_for_you_when_it_was_a_gift(self):
        m = e.ticket_confirmation_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe", "tid")
        self.assertNotIn("bought for you", m["html"])

    def test_ticket_email_mentions_the_rest_of_the_order_only_when_there_is_one(self):
        solo = e.ticket_confirmation_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe", "tid")
        self.assertNotIn("same order", solo["html"])
        self.assertNotIn("same order", solo["text"])
        shared = e.ticket_confirmation_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe", "tid", shared_order=True)
        self.assertIn("Everyone in the same order gets their own email.", shared["html"])
        self.assertIn("Everyone in the same order gets their own email.", shared["text"])

    def test_reminder_email(self):
        m = e.event_reminder_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe One, Yaba", tier_label="General admission × 1")
        self.assertEqual(m["subject"], "Tech Meetup is tomorrow")
        for text in ("Quick details so you can plan your day.", "Get directions",
                     "Show my ticket",
                     "You&#8217;re getting this because you have a ticket for Tech Meetup."):
            self.assertIn(text, m["html"])
        self.assertIn("Sun, 11 Oct 2026 · 9:00 AM WAT at Cafe One, Yaba. Your ticket is inside.", m["html"])
        for gone in ("Before you go", "Have your QR ready", "arriving 10 minutes early"):
            self.assertNotIn(gone, m["html"])
            self.assertNotIn(gone, m["text"])

    def test_host_reminder_email(self):
        m = e.organizer_event_reminder_email("Sam", "Tech Meetup", DATE, TIME, 5, location="Cafe One, Yaba", revenue=Decimal("200"))
        self.assertEqual(m["subject"], "Tech Meetup starts tomorrow")
        for text in ("For organisers", "tickets sold", "No cap", "₦200", "Get ready",
                     "Open the check-in scanner on your phone and test it once", "Add co-hosts who will help at the door",
                     "Share the link one more time for last-minute sales", "Open check-in", "Manage event"):
            self.assertIn(text, m["html"])
        self.assertIn("5 tickets sold so far. Here is your check-in plan.", m["html"])

    def test_host_reminder_hides_revenue_when_not_given(self):
        m = e.organizer_event_reminder_email("Co", "Tech Meetup", DATE, TIME, 5, revenue=None)
        self.assertNotIn("revenue", m["html"])

    def test_milestone_email(self):
        m = e.milestone_reached_email("Sam", "Tech Meetup", 50, 53)
        self.assertEqual(m["subject"], "50 tickets sold for Tech Meetup")
        for text in ("MILESTONE", ">50<", "tickets sold for Tech Meetup", "Your next milestone is <b>100 tickets</b>",
                     "Share event", "See sales", "Milestone emails go out at 1, 10, 25 and 50 tickets, then every 100."):
            self.assertIn(text, m["html"])
        self.assertIn("Nice work. Keep it going.", m["html"])

    def test_next_milestones_follow_the_schedule(self):
        self.assertEqual([e._next_milestone(n) for n in (1, 10, 25, 50, 100, 200)], [10, 25, 50, 100, 200, 300])

    def test_published_email(self):
        m = e.event_published_email("Sam", "Tech Meetup", DATE, TIME, "Cafe One, Yaba", "https://usebyro.com/discover/x",
                                    tickets_label="General admission · Free")
        self.assertEqual(m["subject"], "Tech Meetup is live")
        for text in ("Your event page is up and tickets are on sale.", "Share it now", "WhatsApp", "Post on X",
                     "https://wa.me/?text=", "twitter.com/intent/tweet", "General admission · Free", "View event page",
                     "Manage event", "Sharing in the first hour helps early sales", "you published an event on Byro."):
            self.assertIn(text, m["html"])

    def test_cohost_email(self):
        m = e.cohost_invite_email("Tech Meetup", "Sam", "https://x/accept", is_new_user=True,
                                  date=DATE, time=TIME, location="Cafe One, Yaba")
        self.assertEqual(m["subject"], "Sam invited you to co-host Tech Meetup")
        for text in ("Invite", "As a co-host you can", "See the guest list and check people in",
                     "Edit event details and share the event", "payouts or bank details", "Accept invite",
                     "Not expecting this? Just ignore this email. Nothing changes unless you accept.",
                     "create one when you accept", "Sam added this email as a co-host"):
            self.assertIn(text, m["html"])
        self.assertNotIn("[EXPIRY]", m["html"])
        self.assertIn("Accept to help manage the event and check guests in.", m["html"])

    def test_check_in_helpers_are_not_told_they_can_edit(self):
        m = e.cohost_invite_email("Tech Meetup", "Sam", "https://x", role="checkin")
        self.assertNotIn("Edit event details", m["html"])
        self.assertIn("You won&#8217;t be able to edit the event", m["html"])

    def test_payout_requested_email(self):
        m = e.payout_requested_email("Sam", 200, "GTBank", "0123456789", event_name="Tech Meetup",
                                     requested_at="5 Oct 2026, 2:10 PM", reference="BYR-PO-000007")
        self.assertEqual(m["subject"], "We got your payout request for ₦200")
        for text in ("We&#8217;re processing it today.", "AMOUNT", "₦200", "GTBank ••••6789",
                     "5 Oct 2026, 2:10 PM", "BYR-PO-000007", "Requested", "Approved", "Today", "Paid to your bank",
                     "View payouts", "Didn&#8217;t request it? Reply right away."):
            self.assertIn(text, m["html"])
        self.assertNotIn("Tech Meetup", m["html"])  # the design has no event row

    def test_payout_paid_email(self):
        m = e.payout_completed_email("Sam", 200, "GTBank", "0123456789", paid_on="6 Oct 2026", reference="BYR-PO-000007")
        self.assertEqual(m["subject"], "₦200 has been sent to your bank")
        for text in ("PAID", "₦200", "has been sent to your bank", "GTBank ••••6789", "6 Oct 2026", "BYR-PO-000007",
                     "Depending on your bank", "reply with the reference above", "View payouts"):
            self.assertIn(text, m["html"])

    def test_event_names_cannot_inject_html(self):
        evil = "<script>alert(1)</script>"
        for m in (
            e.ticket_confirmation_email("T", evil, DATE, TIME, evil, "x"),
            e.event_reminder_email("T", evil, DATE, TIME, evil),
            e.organizer_event_reminder_email("T", evil, DATE, TIME, 1, location=evil),
            e.milestone_reached_email("T", evil, 10, 10),
            e.event_published_email("T", evil, DATE, TIME, evil, "https://x"),
            e.cohost_invite_email(evil, evil, "https://x"),
        ):
            self.assertNotIn("<script>", m["html"])


class NoRepeatedSubjectTests(SimpleTestCase):

    def test_emails_dont_repeat_their_subject_as_a_heading(self):
        mails = [
            e.event_reminder_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe One, Yaba"),
            e.organizer_event_reminder_email("Sam", "Tech Meetup", DATE, TIME, 5),
            e.event_published_email("Sam", "Tech Meetup", DATE, TIME, "Cafe One", "https://x/e"),
            e.cohost_invite_email("Tech Meetup", "Sam", "https://x/e"),
            e.payout_requested_email("Sam", 200, "GTBank", "0123456789"),
        ]
        for mail in mails:
            self.assertNotIn('<h1 class="h1"', mail["html"], mail["subject"])


class OrganizerMessageTests(SimpleTestCase):

    def test_the_subject_is_the_subject_line_and_not_repeated_inside(self):
        mail = e.organizer_message_email("Ada Obi", "GDGoC UNILAG", "announce", "Hello {{name}}, big news",
                                         "First paragraph.\n\nSecond one.")
        self.assertEqual(mail["subject"], "Hello Ada, big news")
        self.assertNotIn("big news", mail["html"])
        self.assertNotIn('<h1 class="h1"', mail["html"])
        self.assertIn("First paragraph.", mail["html"])


    def mail(self, body):
        return e.organizer_message_email("Ada Obi", "GDGoC UNILAG", "announce", "Hi", body)

    def test_bold_italic_links_and_bullets_become_formatting(self):
        mail = self.mail("**Big news** and _small print_.\n\nRead [the details](https://example.com/a_b?x=1&y=2).\n\n"
                         "Bring:\n- a laptop\n- **your** ID")
        self.assertIn("<strong>Big news</strong>", mail["html"])
        self.assertIn("<em>small print</em>", mail["html"])
        self.assertIn('href="https://example.com/a_b?x=1&amp;y=2"', mail["html"])
        self.assertIn(">the details</a>", mail["html"])
        self.assertEqual(mail["html"].count("<li "), 2)
        self.assertIn("<strong>your</strong>", mail["html"])
        self.assertIn("Bring:", mail["html"])

    def test_the_text_version_has_no_markers_and_spells_links_out(self):
        mail = self.mail("**Big news** and _small print_. See [the details](https://example.com).\n\n- one\n- two")
        self.assertIn("Big news and small print. See the details (https://example.com).", mail["text"])
        self.assertIn("- one\n- two", mail["text"])
        self.assertNotIn("**", mail["text"])

    def test_html_typed_by_the_organiser_is_never_treated_as_html(self):
        mail = self.mail('<script>alert(1)</script> <b>hi</b> [x](javascript:alert(1)) [y](https://a.com/"onmouseover="z)')
        self.assertNotIn("<script>", mail["html"])
        self.assertNotIn("<b>", mail["html"])
        self.assertNotIn('href="javascript', mail["html"])
        self.assertNotIn('onmouseover="z', mail["html"].replace("&quot;", ""))  # quote can't leave the attribute
        self.assertIn("&lt;script&gt;", mail["html"])

    def test_underscores_inside_words_and_links_are_left_alone(self):
        mail = self.mail("Use snake_case_names and see https://example.com/a_b_c today.")
        self.assertNotIn("<em>", mail["html"])
        self.assertIn("snake_case_names", mail["html"])

    CARD = {"date": "Sat 5 Dec", "time": "6:00 PM", "location": "Yaba", "url": "https://usebyro.com/discover/x"}

    def test_an_event_update_has_no_date_time_or_venue_and_a_view_ticket_button(self):
        card = {**self.CARD, "ticket_url": "https://usebyro.com/ticket/abc"}
        mail = e.organizer_message_email("Ada", "GDGoC", "update", "Venue changed", "New venue.", event=card)
        for gone in ("Get tickets", "View event", "Sat 5 Dec", "6:00 PM", ">Date<", ">Venue<", "Yaba", "discover/x"):
            self.assertNotIn(gone, mail["html"], gone)
            self.assertNotIn(gone, mail["text"], gone)
        self.assertIn("View ticket", mail["html"])
        self.assertIn('href="https://usebyro.com/ticket/abc"', mail["html"])
        self.assertIn("View ticket: https://usebyro.com/ticket/abc", mail["text"])

    def test_the_organisers_test_copy_of_an_update_still_has_a_working_button(self):
        mail = e.organizer_message_email("Ada", "GDGoC", "update", "Hi", "Body.", event=self.CARD)
        self.assertIn("View ticket", mail["html"])
        self.assertIn("https://usebyro.com/discover/x", mail["html"])

    def test_an_event_update_keeps_its_own_badge_and_footer_whatever_the_message_looks_like(self):
        for body in ("Plain text.", "Intro\n- a\n- b", "**Bold** text\n\n- last block is a list"):
            mail = e.organizer_message_email("Ada", "GDGoC", "update", "Venue changed", body, unfollow_url="https://u/unfollow")
            self.assertIn("Event update", mail["html"], body)
            self.assertNotIn("Announcement", mail["html"], body)
            self.assertIn("you have a ticket for this event", mail["html"], body)
            self.assertNotIn("unfollow", mail["html"].lower(), body)
            self.assertNotIn("Unfollow", mail["text"], body)

    def test_an_announcement_keeps_its_badge_and_unfollow_link_with_lists_and_links(self):
        mail = e.organizer_message_email("Ada", "GDGoC", "announce", "News", "- a\n- b", unfollow_url="https://u/unfollow")
        self.assertIn("Announcement", mail["html"])
        self.assertIn("https://u/unfollow", mail["html"])
        self.assertIn("Unfollow: https://u/unfollow", mail["text"])

    def test_an_announcement_still_has_the_get_tickets_button(self):
        mail = e.organizer_message_email("Ada", "GDGoC", "announce", "New event", "Come.", event=self.CARD)
        self.assertIn("Get tickets", mail["html"])
        self.assertIn("Get tickets: https://usebyro.com/discover/x", mail["text"])

    def test_plain_messages_are_unchanged(self):
        mail = self.mail("Line one\nline two\n\nSecond paragraph.")
        self.assertIn("Line one<br>line two", mail["html"])
        self.assertIn("Second paragraph.", mail["html"])
        self.assertIn("Line one\nline two\n\nSecond paragraph.", mail["text"])


class TicketImageTests(SimpleTestCase):

    def test_the_ticket_image_is_a_valid_png_with_the_wide_card_layout(self):
        png = generate_ticket_png(
            event_name="Tech Meetup", date_str=DATE, time_str=TIME, location="Cafe One, Yaba",
            attendee_name="Tunde Bello", ticket_id="t", qr_data="00000000-0000-4000-8000-000000000001",
            tier_name="General admission", hosted_by="byro", price_label="Free", attendee_email="tunde@example.com",
        )
        img = Image.open(io.BytesIO(png))
        self.assertEqual(img.format, "PNG")
        self.assertGreater(img.width, img.height)          # a wide ticket
        self.assertEqual(img.getpixel((2, 2)), (243, 246, 251))  # the #F3F6FB page behind the card

    def test_very_long_names_still_render(self):
        png = generate_ticket_png(
            event_name="A " * 80, date_str=DATE, time_str=TIME, location="V" * 200, attendee_name="N" * 200,
            ticket_id="t", qr_data="abc", tier_name="T" * 100, hosted_by="H" * 100, price_label="₦1,000,000",
            attendee_email="e" * 120 + "@example.com",
        )
        self.assertEqual(Image.open(io.BytesIO(png)).format, "PNG")


class ReminderPrivacyTests(PaymentTestBase):

    def test_co_hosts_get_the_organiser_reminder_without_the_revenue_figure(self):
        from django.contrib.auth import get_user_model
        from django.utils import timezone
        from .test_refunds import paid_order

        User = get_user_model()
        tomorrow = timezone.now().date() + datetime.timedelta(days=1)
        event = make_event(self.owner, name='Tomorrow Event', ticket_price=Decimal('5000'), capacity=100)
        event.day = tomorrow
        event.save()
        paid_order(event, subtotal='5000.00', fee='250.00', seats=1)
        helper = User.objects.create_user(email='cohost@example.com')
        EventCoHost.objects.create(
            event=event, user=helper, added_by=self.owner, status=EventCoHost.STATUS_ACCEPTED, role='manager',
        )

        sent = {}

        def capture(to, subject, html, text=None, attachments=None):
            sent.setdefault(to, []).append((subject, html))

        with patch('bryo.mailer.send_email', side_effect=capture):
            call_command('send_event_reminders')

        owner_mail = next(h for s, h in sent['owner@example.com'] if 'starts tomorrow' in s)
        helper_mail = next(h for s, h in sent['cohost@example.com'] if 'starts tomorrow' in s)
        self.assertIn('revenue', owner_mail)
        self.assertIn('₦5,000', owner_mail)
        self.assertNotIn('revenue', helper_mail)
        self.assertNotIn('₦5,000', helper_mail)


class SuspensionAndResponsiveTests(SimpleTestCase):

    def test_suspended_emails_say_what_happens_next(self):
        guest = e.event_suspended_email("Tunde Bello", "Tech Meetup", DATE, TIME, "Cafe One, Yaba")
        self.assertEqual(guest["subject"], "Tech Meetup is on hold")
        self.assertIn("Your ticket is safe", guest["html"])
        self.assertIn("you get a refund", guest["html"])
        host = e.organizer_event_suspended_email("Sam", "Tech Meetup", DATE, TIME, "Cafe One, Yaba")
        self.assertEqual(host["subject"], "Your event Tech Meetup has been suspended")
        self.assertIn("doesn&#8217;t currently meet our", host["html"])
        self.assertIn("a pause, not a decision", host["html"])
        self.assertIn("reach out shortly", host["html"])
        self.assertIn("just reply to this email", host["text"])
        self.assertNotIn('class="btn"', host["html"])
        self.assertNotIn("dashboard", host["html"].lower())

    def test_event_names_are_escaped(self):
        for mail in (e.event_suspended_email("T", "<script>x</script>", DATE, TIME, ""),
                     e.organizer_event_suspended_email("T", "<script>x</script>", DATE, TIME, ""),
                     e.event_reinstated_email("T", "<script>x</script>", DATE, TIME, ""),
                     e.organizer_event_reinstated_email("T", "<script>x</script>", DATE, TIME, "")):
            self.assertNotIn("<script>x", mail["html"])

    def test_every_email_works_on_a_phone(self):
        mails = [
            e.ticket_confirmation_email("Tunde Bello", "Tech Meetup", DATE, TIME, "Cafe One, Yaba", "abc"),
            e.event_reminder_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe One, Yaba"),
            e.event_suspended_email("Tunde", "Tech Meetup", DATE, TIME, "Cafe One, Yaba"),
            e.payout_completed_email("Sam", 200, "GTBank", "0123456789"),
        ]
        for mail in mails:
            html = mail["html"]
            self.assertIn('name="viewport"', html)
            self.assertIn("@media only screen and (max-width:480px)", html)
            self.assertIn('class="outer"', html)
