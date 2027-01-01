#!/bin/sh
# Serves the page. Everything else, such as connecting a TV, is done there.
cd /app || exit 1
PYTHONPATH=/app python /mark_keys.py || echo "The saved pairings could not be updated. If the TV refuses, connect it again on the page."
exec python -m tuner --port 8080
