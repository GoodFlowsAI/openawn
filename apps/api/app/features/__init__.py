"""One folder per product feature, each with the same four folders:

app/       entry points: routes.py (HTTP endpoints), schemas.py, jobs.py (worker handlers)
usecases/  one action per file, plus ports.py (interfaces for repos and outside services)
domain/    plain dataclasses and business rules; no framework imports
repo/      database code: tables.py (SQLAlchemy) and repositories

Imports only point inward: app -> usecases -> domain. See CLAUDE.md, "Inside a feature".
"""
