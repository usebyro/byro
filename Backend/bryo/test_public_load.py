"""Staying up in a ticket rush: cheap public pages, shared answers for signed-out visitors, and no sales after the end."""
import datetime
import os
import runpy
import threading
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.cache import caches
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from . import background
from .models import Event, TicketTier
from .test_payments import make_event

User = get_user_model()
LOCMEM = 'django.core.cache.backends.locmem.LocMemCache'
CACHES_ON = {'default': {'BACKEND': LOCMEM, 'LOCATION': 't-default'}, 'public': {'BACKEND': LOCMEM, 'LOCATION': 't-public'}}


class PublicEventTests(TestCase):
    def setUp(self):
        self.anon = APIClient()

    def add_events(self, count, start=0):
        for i in range(start, start + count):
            owner = User.objects.create_user(email=f'o{i}@example.com')
            event = make_event(owner, name=f'Event {i}', ticket_price=Decimal('1000'))
            TicketTier.objects.create(event=event, name='GA', price=Decimal('1000'))
            TicketTier.objects.create(event=event, name='VIP', price=Decimal('2000'))

    def queries(self, path, client=None):
        with CaptureQueriesContext(connection) as q:
            self.assertEqual((client or self.anon).get(path).status_code, 200)
        return len(q)

    def test_each_extra_event_adds_few_queries(self):
        self.add_events(5)
        small = self.queries('/api/events/?sort=trending')
        self.add_events(10, start=5)
        self.assertLessEqual((self.queries('/api/events/?sort=trending') - small) / 10, 2)

    def test_limit_and_offset_page_through_every_event_once(self):
        self.add_events(7)
        pages = [self.anon.get(f'/api/events/?limit=3&offset={o}').json() for o in (0, 3, 6)]
        self.assertEqual([len(p) for p in pages], [3, 3, 1])
        self.assertEqual(len({e['slug'] for p in pages for e in p}), 7)

    def test_one_request_cannot_ask_for_more_than_the_cap(self):
        self.add_events(4)
        with patch('bryo.views.EVENT_LIST_MAX', 2):
            for query in ('', '?limit=9999', '?limit=0', '?limit=-3', '?limit=abc&offset=xyz'):
                self.assertEqual(len(self.anon.get(f'/api/events/{query}').json()), 2, query)

    def test_categories_count_public_events(self):
        self.add_events(2)
        Event.objects.update(category='nightlife')
        body = self.anon.get('/api/events/categories/').json()
        self.assertEqual(body['total_events'], 2)
        self.assertEqual({c['value']: c['count'] for c in body['categories']}['nightlife'], 2)
        self.assertEqual(len(body['categories']), len(Event.CATEGORY_CHOICES))

    def test_the_organiser_name_is_never_an_email(self):
        self.add_events(1)
        Event.objects.update(hosted_by='someone@example.com')
        slug = Event.objects.get().slug
        self.assertNotIn('@', self.anon.get(f'/api/events/{slug}/').json()['owner_name'])

    @override_settings(CACHES=CACHES_ON)
    def test_repeat_visits_when_signed_out_cost_no_queries(self):
        caches['public'].clear()
        self.add_events(3)
        slug = Event.objects.first().slug
        for path in ('/api/events/?sort=trending', '/api/events/categories/', f'/api/events/{slug}/', f'/api/events/{slug}/tiers/'):
            first = self.anon.get(path).json()
            self.assertEqual(self.queries(path), 0, path)
            self.assertEqual(self.anon.get(path).json(), first)

    @override_settings(CACHES=CACHES_ON)
    def test_signed_in_people_never_get_or_leave_a_shared_answer(self):
        caches['public'].clear()
        self.add_events(1)
        event = Event.objects.get()
        owner = APIClient()
        owner.force_authenticate(event.owner)
        for path, pick in ((f'/api/events/{event.slug}/', lambda b: b), ('/api/events/', lambda b: b[0])):
            self.assertTrue(pick(owner.get(path).json())['role']['is_owner'])
            self.assertFalse(pick(self.anon.get(path).json())['role']['is_owner'])
            self.assertIsNone(pick(self.anon.get(path).json())['owner_email'])
            self.assertTrue(pick(owner.get(path).json())['role']['is_owner'])


class EndedEventTests(TestCase):
    def setUp(self):
        self.event = make_event(User.objects.create_user(email='org@example.com'), ticket_price=Decimal('0'))

    def ends(self, **fields):
        for name, value in fields.items():
            setattr(self.event, name, value)
        return self.event.ends_at()

    def test_end_time_follows_the_event_page(self):
        day, lagos = datetime.date(2026, 11, 20), ZoneInfo('Africa/Lagos')
        self.assertEqual(self.ends(day=day, timezone='Africa/Lagos'), datetime.datetime(2026, 11, 20, 21, tzinfo=lagos))
        self.assertEqual(self.ends(timezone='GMT+0:00 Lagos'), datetime.datetime(2026, 11, 20, 21, tzinfo=lagos))
        self.assertEqual(self.ends(time_to=datetime.time(2)), datetime.datetime(2026, 11, 21, 2, tzinfo=lagos))
        self.assertEqual(self.ends(time_to=None), datetime.datetime(2026, 11, 20, 23, 59, 59, tzinfo=lagos))
        self.assertEqual(self.ends(timezone='America/New_York', time_to=datetime.time(20)),
                         datetime.datetime(2026, 11, 21, 1, tzinfo=datetime.timezone.utc))

    def register(self):
        return APIClient().post(f'/api/events/{self.event.slug}/register/', {'name': 'A', 'email': 'a@example.com'}, format='json')

    def test_registration_stops_when_the_event_ends(self):
        Event.objects.update(day=datetime.date(2026, 1, 1))
        r = self.register()
        self.assertEqual((r.status_code, r.json()['error']), (400, 'This event has ended.'))
        self.assertFalse(self.event.tickets.exists())

    def test_registration_is_open_before_then(self):
        self.assertEqual(self.register().status_code, 201)

    @patch('bryo.views.check_and_remember_verification', return_value=True)
    @patch('bryo.views.requests.post')
    def test_paid_checkout_stops_when_the_event_ends(self, paystack, _check):
        Event.objects.update(day=datetime.date(2026, 1, 1), ticket_price=Decimal('1000'))
        r = APIClient().post('/api/payments/initialize/', {
            'event_slug': self.event.slug, 'quantity': 1, 'customer_email': 'a@example.com',
            'customer_name': 'A', 'turnstile_token': 'x'}, format='json')
        self.assertEqual((r.status_code, r.json().get('error')), (400, 'This event has ended.'))
        paystack.assert_not_called()


class AfterReplyTests(TestCase):
    def test_work_runs_off_the_request_and_errors_are_logged_not_raised(self):
        done = []
        with patch('bryo.background.RUN_NOW', False), patch('bryo.background.close_old_connections'), \
                patch('bryo.background._pool', ThreadPoolExecutor(max_workers=1)) as pool, \
                self.assertLogs('bryo.background', 'ERROR'):
            background.after_reply(lambda: 1 / 0)
            background.after_reply(lambda: done.append(threading.current_thread() is threading.main_thread()))
            pool.shutdown(wait=True)
        self.assertEqual(done, [False])


class ServerSetupTests(TestCase):
    def test_gunicorn_serves_many_requests_at_once_from_one_process(self):
        with patch.dict('os.environ'):
            os.environ.pop('WEB_CONCURRENCY', None)
            os.environ.pop('GUNICORN_THREADS', None)
            conf = runpy.run_path(str(Path(__file__).resolve().parent.parent / 'gunicorn.conf.py'))
        self.assertEqual((conf['worker_class'], conf['workers']), ('gthread', 1))
        self.assertGreaterEqual(conf['threads'], 8)
