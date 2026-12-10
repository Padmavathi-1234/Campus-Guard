#!/bin/sh
# Migrate first, then serve. Failures stop the container instead of serving stale code.
set -eu

alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
