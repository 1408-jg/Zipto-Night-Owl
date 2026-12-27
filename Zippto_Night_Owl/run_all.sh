#!/usr/bin/env bash
# Rebuilds everything from data/raw. Needs Python packages (requirements.txt) and PostgreSQL 16+.
# Set PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE for your server. Run from the project root.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data/cleaned data/processed outputs/charts outputs/tables outputs/reports/logs
python src/build_scripts.py
for f in src/0*.py; do echo "== $f"; python "$f" > "outputs/reports/logs/$(basename "$f" .py).txt"; done
for f in sql/0*.sql; do echo "== $f"; psql -X -q -f "$f" > "outputs/reports/logs/$(basename "$f" .sql).txt" 2>&1 || { cat "outputs/reports/logs/$(basename "$f" .sql).txt"; exit 1; }; done
python src/validate.py
python src/build_reports.py
python src/build_dashboard.py
echo "DONE"
