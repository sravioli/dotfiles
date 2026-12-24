#!/bin/sh
# Turns on the firewall, LACT (GPU control) and profile-sync-daemon (browser profiles in RAM).
set -e
# needs a running systemd (test/container.sh has none)
[ -d /run/systemd/system ] || exit 0

if command -v ufw >/dev/null; then
  # rules first, so turning it on never cuts off SSH
  sudo ufw allow 22/tcp
  sudo ufw allow 51820/udp # WireGuard
  sudo ufw --force enable
  sudo systemctl enable ufw.service
fi
if command -v lact >/dev/null; then sudo systemctl enable --now lactd.service; fi
# not --now: it moves browser profiles, so it starts at the next login, with the browsers closed
if command -v profile-sync-daemon >/dev/null; then systemctl --user enable psd.service; fi
