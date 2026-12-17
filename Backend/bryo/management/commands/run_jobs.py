"""
Every background job in one command, for a single scheduled service (Railway cron, every 5 minutes).
Each job runs on its own cadence (see EVERY below), so most runs only do the 5-minute work:

    python manage.py run_jobs

- send_scheduled_messages: organiser messages whose send time has come
- process_refunds: finish refunds an admin approved
- process_merch_orders: free held merch stock, tell organisers when merch money becomes available, remind
  them about orders they have not started (10 days), cancel and refund those left 14 days, retry stuck merch refunds.
  Safe to run every time: each order is reminded and announced once.
- reconcile_pending_payments: check payments still pending with the provider and issue tickets for any that were
  actually paid (missed webhook, buyer closed the page). Runs before the abandoned-checkout job.
- send_abandoned_checkout_reminders: one "finish my order" email to buyers who left a payment unfinished
  for 3 hours, and mark payments left pending for 24 hours as abandoned. Each payment is emailed once.
- send_sales_summaries: the 8 AM daily sales summary for organisers who chose it in Settings (once a day each,
  from 8 AM in their own time zone).
- send_event_reminders: the day-before emails, from 09:00 Lagos time. Each event is only
  reminded once (Event.reminder_sent_at), so the first run after 09:00 sends and later runs skip.

Each job runs on its own: one failing is logged and the others still run. The command exits
non-zero if any failed, so the host shows the run as failed.
"""
import logging
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

logger = logging.getLogger(__name__)

LAGOS = ZoneInfo('Africa/Lagos')
REMINDERS_FROM_HOUR = 9

# How often each job really runs, in 5-minute runs. The host wakes this command every 5 minutes, but only
# scheduled messages need that precision; the rest do a database sweep that finds nothing nearly every time.
# Every job is safe to run late (each claims its work once), so the slower ones just wait for their turn.
EVERY = {
    'send_scheduled_messages': 1,           # 5 min: organisers pick an exact send time
    'process_refunds': 3,                   # 15 min: a safety net; the dashboard drives refunds while it is open
    'process_merch_orders': 3,              # 15 min: reminders are in days, refund retries wait 5 minutes anyway
    'reconcile_pending_payments': 1,        # every run, but it backs off by payment age itself
    'send_abandoned_checkout_reminders': 3, # 15 min: reminds after 3 hours
    'send_sales_summaries': 6,              # 30 min: "from 8 AM" in each person's time zone
    'send_event_reminders': 6,              # 30 min: "from 09:00 Lagos", once per event
}


def due_jobs(now_ts, force=False):
    """The jobs whose turn it is. `now_ts` is epoch seconds; the turn counter is the 5-minute slot since 1970."""
    slot = int(now_ts // 300)
    return [job for job, every in EVERY.items() if force or slot % every == 0]


class Command(BaseCommand):
    help = 'Run scheduled messages, refunds, merch orders and (from 09:00 Lagos) event reminders. Schedule every 5 minutes; each job runs on its own cadence.'

    def add_arguments(self, parser):
        parser.add_argument('--all', action='store_true', help="Run every job now, ignoring the schedule.")

    def handle(self, *args, **options):
        jobs = due_jobs(time.time(), force=options['all'])
        if datetime.now(LAGOS).hour < REMINDERS_FROM_HOUR and 'send_event_reminders' in jobs:
            jobs.remove('send_event_reminders')

        failed = []
        for job in jobs:
            try:
                call_command(job, stdout=self.stdout, stderr=self.stderr)
            except Exception:
                logger.exception('Scheduled job %s failed', job)
                failed.append(job)
        if failed:
            raise CommandError(f"Failed: {', '.join(failed)}")
        self.stdout.write(f"Ran: {', '.join(jobs) or 'nothing due'}")
