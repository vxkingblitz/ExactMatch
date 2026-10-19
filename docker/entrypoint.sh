#!/bin/sh
set -eu
python -m flask --app app:create_app init-db
python -m flask --app app:create_app seed-demo-if-empty
exec "$@"
