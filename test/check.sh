#!/bin/sh
# Fast checks (seconds): renders every script template, syntax-checks every script, then applies the
# dotfiles into a throwaway home with scripts off. Touches nothing in your real home or chezmoi state.
set -eu
# git sets this while committing; chezmoi's external clones would otherwise write into the commit's index
unset GIT_INDEX_FILE
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/home"; touch "$tmp/chezmoi.toml"
cm() {
  chezmoi --source "$repo" --destination "$tmp/home" --config "$tmp/chezmoi.toml" \
    --persistent-state "$tmp/state.boltdb" --cache "$tmp/cache" "$@"
}

for f in "$repo"/.chezmoiscripts/*; do
  echo "script: ${f#"$repo"/}"
  case $f in
    *.tmpl) cm execute-template < "$f" > "$tmp/script" ;;
    *) cp "$f" "$tmp/script" ;;
  esac
  sh -n "$tmp/script"
  if command -v shellcheck >/dev/null; then shellcheck -s sh "$tmp/script"; fi
done
# repo-only scripts that the setup scripts install, and sh scripts deployed as files
for f in "$repo"/dnscrypt/odoh-relay-rank "$repo"/dnscrypt/90-odoh-relay-rank "$repo"/dot_config/soulseek/executable_port-up.sh; do
  echo "script: ${f#"$repo"/}"
  sh -n "$f"
  if command -v shellcheck >/dev/null; then shellcheck -s sh "$f"; fi
done

echo "apply into a temporary home"
cm apply --exclude scripts
# repo-only folders must stay out of $HOME (.chezmoiignore)
for d in test zen dnscrypt README.md cog.toml; do
  [ ! -e "$tmp/home/$d" ] || { echo "$d was deployed to \$HOME; add it to .chezmoiignore"; exit 1; }
done
echo "ok"
