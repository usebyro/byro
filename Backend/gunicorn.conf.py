"""
Gunicorn reads this file by itself when it starts from this folder, whatever start command the host uses.

Its default is ONE request at a time, so one slow request (such as waiting on Paystack) holds up everyone.
Threads let the others carry on.

Browsing is cheap, but each checkout needs real processing time and one worker can only use about one CPU core.
For a big ticket sale, set WEB_CONCURRENCY to the number of cores (each worker needs its own memory). Rate limits
and passed bot checks then move from memory to the database so the workers agree; see CACHES in settings.py.

Database connections used: up to WEB_CONCURRENCY x (GUNICORN_THREADS + 4 for background work).
"""
import os

worker_class = 'gthread'
workers = int(os.getenv('WEB_CONCURRENCY', '1'))
threads = int(os.getenv('GUNICORN_THREADS', '16'))
