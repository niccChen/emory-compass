#!/usr/bin/env bash
# Applies every migration to a throwaway Postgres database with a small Supabase-like
# auth schema, then runs the SQL tests. Needs a local Postgres you can reach with psql.
#   PGHOST=/tmp PGPORT=55432 PGUSER=postgres tests/sql/run_sql_tests.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DB="${COMPASS_SQL_TEST_DB:-compass_sql_test}"
P=(psql -v ON_ERROR_STOP=1 -q)
"${P[@]}" -d postgres -c "drop database if exists $DB" -c "create database $DB"
"${P[@]}" -d "$DB" -f "$ROOT/tests/sql/supabase_harness.sql"
for f in "$ROOT"/supabase/migrations/*.sql; do "${P[@]}" -d "$DB" -f "$f" >/dev/null; done
for t in "$ROOT"/tests/sql/*_test.sql; do
  echo "== $(basename "$t")"
  "${P[@]}" -d "$DB" -f "$t" 2>&1 | grep -E "ok -|FAILED|passed|ERROR" || true
  "${P[@]}" -d "$DB" -f "$t" >/dev/null 2>&1 || { echo "FAILED: $t"; exit 1; }
done
"${P[@]}" -d postgres -c "drop database if exists $DB"
