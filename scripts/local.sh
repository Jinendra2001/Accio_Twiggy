#!/bin/sh
# Root-level launch and verification for this checkout and standard Python/Node installs.
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/.venv/bin:$PWD/local-data/node/bin:$PWD/local-data/bootstrap/bin:$PWD/local-data/postgres/pgserver/pginstall/bin:$PATH"
export UV_CACHE_DIR="$PWD/local-data/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/local-data/python"
export NPM_CONFIG_CACHE="$PWD/local-data/npm-cache"
if [ -d local-data/pw ]; then export PLAYWRIGHT_BROWSERS_PATH="$PWD/local-data/pw"; fi
if [ -d local-data/pgdata ] && [ -x local-data/postgres/pgserver/pginstall/bin/pg_ctl ]; then
  export PGDATA="$PWD/local-data/pgdata" PGHOST="$PWD/local-data/socket" PGPORT=55439 PGUSER=twiggy
  if ! pg_isready -q -d twiggy; then
    pg_ctl -l "$PWD/local-data/postgres.log" -o "-k '$PGHOST' -p $PGPORT -h ''" start
  fi
fi
cmd=${1:-run}
if [ "$#" -gt 0 ]; then shift; fi
case "$cmd" in
  run) exec uvicorn backend.api:app --host 127.0.0.1 --port 8000 --no-access-log "$@" ;;
  build) cd frontend; exec npm run build ;;
  check) ruff check backend tests evals/run.py; alembic check; exec python -m pytest -q "$@" ;;
  browser) export WEB_URL=${WEB_URL:-http://127.0.0.1:8000}; cd frontend; exec npm test -- "$@" ;;
  eval) exec python -m evals.run "$@" ;;
  *) echo "Use sh scripts/local.sh [run|build|check|browser|eval]" >&2; exit 2 ;;
esac
