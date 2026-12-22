"""Background worker: a separate process that shares the API's code.

Picks jobs from a PostgreSQL queue table (no Redis) and runs each feature's jobs.py:
crawl, embed, re-sync and lead emails.
"""
