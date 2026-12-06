"""Ticket transfer: the link people open, what the page shows, and what happens on accept."""
from unittest.mock import patch

from django.test import override_settings

from .models import Ticket, TicketTransfer
from .test_security_transfers import TransferBase


@override_settings(SITE_URL='https://usebyro.com')
class TransferFlowTests(TransferBase):

    def test_the_link_in_the_email_is_a_page_not_an_api_endpoint(self):
        with patch('bryo.mailer.send_email') as mail:
            res = self.start()
        self.assertEqual(res.status_code, 201)
        key = self.last().transfer_key
        self.assertEqual(res.json()['transfer_url'], f'https://usebyro.com/transfer/{key}')
        html = mail.call_args.args[2]
        self.assertIn(f'https://usebyro.com/transfer/{key}', html)
        self.assertNotIn('/api/', html)

    def test_the_preview_shows_the_event_and_nothing_private(self):
        self.start()
        transfer = self.last()
        res = self.client.get(f'/api/transfers/{transfer.transfer_key}/')
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body['event_name'], self.event.name)
        self.assertEqual(body['from_name'], 'Ada')
        self.assertTrue(body['can_accept'])
        text = str(body)
        for secret in (str(self.ticket.qr_token), str(self.ticket.ticket_id), 'ada@example.com', 'bola@example.com'):
            self.assertNotIn(secret, text)

    def test_an_old_link_previews_as_not_acceptable(self):
        self.start('bola@example.com')
        old = self.last()
        self.start('chidi@example.com')
        body = self.client.get(f'/api/transfers/{old.transfer_key}/').json()
        self.assertFalse(body['can_accept'])
        self.assertIn('no longer valid', body['message'])

    def test_a_private_address_is_not_shown_before_accepting(self):
        self.event.address_private = True
        self.event.location = '12 Secret Street'
        self.event.save()
        self.start()
        body = self.client.get(f'/api/transfers/{self.last().transfer_key}/').json()
        self.assertEqual(body['location'], '')

    def test_accepting_gives_the_ticket_a_new_qr_and_emails_both_people(self):
        self.start()
        old_token = self.ticket.qr_token
        with patch('bryo.views.send_ticket_confirmation_email') as ticket_mail, \
                patch('bryo.mailer.send_email') as mail:
            res = self.accept(self.last())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['ticket_url'], f'https://usebyro.com/ticket/{self.ticket.ticket_id}')
        self.ticket.refresh_from_db()
        self.assertNotEqual(self.ticket.qr_token, old_token)
        self.assertEqual(self.ticket.current_owner_email, 'bola@example.com')
        # The new holder gets the ticket itself, the sender gets a short confirmation.
        self.assertEqual(ticket_mail.call_args.args[2], 'bola@example.com')
        self.assertEqual(mail.call_args.args[0], 'ada@example.com')
        self.assertIn('accepted your ticket', mail.call_args.args[1])

    def test_the_old_qr_no_longer_matches_a_ticket(self):
        self.start()
        old_token = self.ticket.qr_token
        self.accept(self.last())
        self.assertFalse(Ticket.objects.filter(qr_token=old_token).exists())

    def test_a_used_up_link_previews_as_done(self):
        self.start()
        transfer = self.last()
        self.accept(transfer)
        body = self.client.get(f'/api/transfers/{transfer.transfer_key}/').json()
        self.assertTrue(body['accepted'])
        self.assertFalse(body['can_accept'])
