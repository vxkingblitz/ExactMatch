#!/bin/sh
set -eu
python -m flask --app app:create_app prepare-db
exec "$@"
