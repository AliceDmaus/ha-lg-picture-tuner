#!/bin/sh
# Pairs with the TV from the app's options when needed, then serves the page.
cd /app || exit 1
PYTHONPATH=/app python /mark_keys.py || echo "The saved pairings could not be updated. If the TV refuses, restart this app."
ip=$(python -c 'import json; print((json.load(open("/data/options.json")).get("tv_ip") or "").strip())')
# Also for a TV that is paired already: after a reset it has forgotten this app and has to be asked again.
if [ -n "$ip" ]; then
  python -m tuner setup --ip "$ip" || echo "No answer from the TV or not paired. If the page cannot reach it, turn the TV on and restart this app."
fi
# Wait instead of exiting: a restart loop would keep asking the TV.
[ -f /data/config.json ] || echo "No TV yet. Set the TV address in the app's configuration and restart the app."
until [ -f /data/config.json ]; do sleep 2; done
exec python -m tuner --port 8080
