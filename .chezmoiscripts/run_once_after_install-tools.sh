#!/bin/sh
# Command-line tools and apps that don't come from pacman. A failed one is reported and doesn't stop the apply.
failed() { echo "$1 failed to install; install it by hand"; }

if command -v uv >/dev/null; then
  for t in posting grip; do uv tool install "$t" || failed "$t"; done
  uv tool install specify-cli --from "git+https://github.com/github/spec-kit.git@v1.5.1" || failed specify-cli
fi

if command -v npm >/dev/null; then
  for t in @openai/codex @fission-ai/openspec; do
    npm ls -g "$t" >/dev/null 2>&1 || sudo npm install -g "$t" || failed "$t"
  done
fi

# needs a running system (test/container.sh has none)
if command -v flatpak >/dev/null && [ -d /run/systemd/system ]; then
  if ! { sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo &&
    sudo flatpak install -y --noninteractive --or-update flathub org.vinegarhq.Sober; }; then failed Sober; fi
fi
