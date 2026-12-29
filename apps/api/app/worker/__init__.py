"""Background worker: a separate process that shares the API's code.

Takes jobs from the PostgreSQL jobs table (no Redis) and runs the handler for
each kind: crawl, embed, re-sync and lead emails. Same four folders as a feature:

app/       main.py (start), runner.py (the loops), handlers.py (job kind -> handler)
usecases/  enqueue_job, run_next_job, requeue_stale_jobs; ports.py (JobRepo, Handler)
domain/    Job, and the retry rules (retry_policy.py)
repo/      tables.py, job_repo.py (the queue SQL: FOR UPDATE SKIP LOCKED)
"""
