#!/bin/sh
set -e

HOST="${POSTGRES_HOST:-db}"
PORT="${POSTGRES_PORT:-5432}"

echo "Ожидание PostgreSQL ${HOST}:${PORT}…"
python - "$HOST" "$PORT" <<'PY'
import socket
import sys
import time

host, port = sys.argv[1], int(sys.argv[2])
deadline = time.time() + 90
while time.time() < deadline:
    try:
        with socket.create_connection((host, port), timeout=2):
            print("PostgreSQL доступен")
            break
    except OSError:
        time.sleep(1)
else:
    sys.exit(f"PostgreSQL {host}:{port} недоступен")
PY

python manage.py migrate --noinput

if [ "${SEED_DEMO:-1}" = "1" ]; then
    python manage.py seed_demo --if-empty
fi

exec python manage.py runserver 0.0.0.0:8000 --noreload
