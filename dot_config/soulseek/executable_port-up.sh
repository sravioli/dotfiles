#!/bin/sh
# gluetun runs this with the forwarded port; soulseek-port.path restarts slskd when port.env changes.
case "$1" in ''|*[!0-9]*) echo "port-up: bad port '$1'" >&2; exit 1;; esac
new="SLSKD_SLSK_LISTEN_PORT=$1"
[ "$(cat /config/port.env 2>/dev/null)" = "$new" ] && exit 0
echo "$new" > /config/port.env
echo "port-up: slskd listen port set to $1"
