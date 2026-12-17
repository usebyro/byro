"""run_jobs: the one scheduled command that runs every background job."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import SimpleTestCase

from bryo.management.commands.reconcile_pending_payments import due_for_check
from bryo.management.commands.run_jobs import EVERY

LAGOS = 'bryo.management.commands.run_jobs.datetime'
NOW = datetime(2026, 10, 15, 12, 0, tzinfo=timezone.utc)


class RunJobsTests(SimpleTestCase):

    def run_at(self, hour, fail=None, slot=0, force=False):
        """Run the command at a given 5-minute slot (slot 0 is when every job is due)."""
        ran = []

        def fake(name, **kw):
            ran.append(name)
            if name == fail:
                raise RuntimeError('boom')

        with patch('bryo.management.commands.run_jobs.call_command', side_effect=fake), \
                patch('bryo.management.commands.run_jobs.time.time', return_value=slot * 300 + 1), patch(LAGOS) as dt:
            dt.now.return_value = datetime(2026, 10, 15, hour, 0)
            try:
                call_command('run_jobs', *(['--all'] if force else []))
            except CommandError as e:
                return ran, str(e)
        return ran, None

    def test_reminders_wait_until_nine_in_lagos(self):
        self.assertNotIn('send_event_reminders', self.run_at(8)[0])
        self.assertIn('send_event_reminders', self.run_at(9)[0])

    def test_everything_is_due_together_every_half_hour(self):
        self.assertEqual(sorted(self.run_at(10, slot=6 * 100)[0]), sorted(EVERY))

    def test_most_five_minute_runs_only_do_the_light_work(self):
        self.assertEqual(self.run_at(10, slot=1)[0], ['send_scheduled_messages', 'reconcile_pending_payments'])
        self.assertEqual(self.run_at(10, slot=3)[0], ['send_scheduled_messages', 'process_refunds', 'process_merch_orders',
                                                      'reconcile_pending_payments', 'send_abandoned_checkout_reminders'])

    def test_all_flag_runs_everything_now(self):
        self.assertEqual(sorted(self.run_at(10, slot=1, force=True)[0]), sorted(EVERY))

    def test_a_merch_failure_does_not_stop_reminders(self):
        ran, error = self.run_at(10, fail='process_merch_orders')
        self.assertIn('process_merch_orders', ran)
        self.assertIn('send_event_reminders', ran)
        self.assertIn('process_merch_orders', error)

    def test_one_failing_job_does_not_stop_the_others(self):
        ran, error = self.run_at(10, fail='send_scheduled_messages')
        self.assertEqual(sorted(ran), sorted(EVERY))
        self.assertIn('send_scheduled_messages', error)


class BackoffTests(SimpleTestCase):

    def pay(self, pk, age):
        return SimpleNamespace(pk=pk, created_at=NOW - age)

    def due(self, payment, slot):
        return due_for_check(payment, NOW, slot * 300)

    def test_new_payments_are_checked_every_run(self):
        p = self.pay('a', timedelta(minutes=30))
        self.assertTrue(all(self.due(p, s) for s in range(12)))

    def test_older_payments_are_checked_far_less_often(self):
        six_hours = [self.due(self.pay('a', timedelta(hours=3)), s) for s in range(12)]
        day = [self.due(self.pay('a', timedelta(hours=20)), s) for s in range(288)]
        self.assertEqual(sum(six_hours), 2)      # every 30 minutes
        self.assertEqual(sum(day), 12)           # every 2 hours: 12 checks a day, not 288

    def test_different_payments_do_not_all_land_on_the_same_run(self):
        slots = {next(s for s in range(24) if self.due(self.pay(pk, timedelta(hours=20)), s)) for pk in range(40)}
        self.assertGreater(len(slots), 5)
