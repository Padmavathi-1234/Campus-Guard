#!/bin/sh
# Migrate first, then run the requested command (tests, seed) or serve by default.
# Failures stop the container instead of serving stale code.
set -eu

alembic upgrade head

if [ "$#" -gt 0 ]; then
    exec "$@"
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
