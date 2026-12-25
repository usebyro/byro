"""
Work done after the reply, so a buyer never waits for their ticket image to be drawn and emailed.

A few threads work through a queue. When the server stops normally, it finishes the queue first. A hard kill loses
what is left: the tickets themselves are already saved, and an admin can re-send the email.
"""
import logging
import sys
from concurrent.futures import ThreadPoolExecutor

from django.db import close_old_connections

logger = logging.getLogger(__name__)

RUN_NOW = 'test' in sys.argv  # tests check the result straight away
_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix='after-reply')


def after_reply(work, *args):
    """Run work(*args) in the background. Errors are logged, never raised."""
    if RUN_NOW:
        work(*args)
        return
    _pool.submit(_run, work, args)


def _run(work, args):
    close_old_connections()
    try:
        work(*args)
    except Exception:
        logger.exception('Background work failed: %s', getattr(work, '__name__', work))
    finally:
        close_old_connections()
