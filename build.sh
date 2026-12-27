#!/usr/bin/env bash
# The build on Render (render.yaml): installs the shop and makes its database, with the
# catalogue in it. Every build starts from nothing.
set -o errexit -o nounset -o pipefail

if [ "${RENDER:-}" != "true" ]; then
    echo "build.sh deletes the database, so it runs only on Render." >&2
    exit 1
fi

cd "$(dirname "$0")"
python -m pip install -r requirements.txt

rm -rf db.sqlite3 whoosh_index media staticfiles
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py oscar_populate_countries --initial-only
python manage.py import_parts data/parts-january.csv
