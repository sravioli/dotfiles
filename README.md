# dotfiles

[CachyOS](https://cachyos.org) + [KDE](https://kde.org/plasma-desktop/) ❤️ [Kanagawa](https://github.com/kanagawa-community): my [chezmoi](https://chezmoi.io) setup.

It only works on Arch-based systems, because the scripts use [pacman](https://wiki.archlinux.org/title/Pacman) and [yay](https://github.com/Jguer/yay).

## What's in it

- Shell: [fish](https://fishshell.com) with vi mode, [oh-my-posh](https://ohmyposh.dev), [zoxide](https://github.com/ajeetdsouza/zoxide) and [yazi](https://yazi-rs.github.io)
- Git: git config, [delta](https://github.com/dandavison/delta), [gitui](https://github.com/gitui-org/gitui) and [GitAlias](https://github.com/GitAlias/gitalias)
- Desktop: [Plasma](https://kde.org/plasma-desktop/) with the [Kanagawa Wave theme](https://github.com/kanagawa-community/kde), [icons](https://github.com/kanagawa-community/icons), [cursors](https://github.com/kanagawa-community/cursors) and a profile picture
- Login: [SDDM](https://github.com/sddm/sddm) with [Silent](https://github.com/uiriansan/SilentSDDM) and the [Kanagawa presets](https://github.com/kanagawa-community/silent-sddm)
- Apps: [Spotify](https://www.spotify.com) ([Spicetify](https://spicetify.app)), [Zen](https://zen-browser.app) ([Sine](https://github.com/CosmoCreeper/Sine) mods), [btop](https://github.com/aristocratos/btop) and [bat](https://github.com/sharkdp/bat)
- Packages: repos, AUR and CachyOS gaming ([Steam](https://store.steampowered.com), [Lutris](https://lutris.net), [Heroic](https://heroicgameslauncher.com), [Proton](https://github.com/ValveSoftware/Proton))

[Neovim](https://github.com/sravioli/nvim) and [WezTerm](https://github.com/sravioli/wezterm) have their own repos. The first apply clones them into `~/.config`. After that, chezmoi does not change them.

## Install

Plasma writes its settings back to disk on logout. If you run the apply inside a Plasma session, the logout undoes part of it, especially the panel layout. So run the apply from a text console:

1. Log out.
2. Press Ctrl+Alt+F3.
3. Log in.
4. Run these commands:

```sh
sudo pacman -S chezmoi
chezmoi init --apply sravioli/dotfiles
```

The apply asks for your sudo password a few times. It takes a while, mostly because of AUR builds. If a package fails to build, the apply continues and lists the failure at the end. Every later `chezmoi apply` lists it again until the package is installed.

After the apply, reboot from the console to get the new login screen.

<details>
<summary>If Ctrl+Alt+F3 doesn't switch to the console</summary>

1. In Konsole, run `sudo chvt 3`.
2. Log in there.
3. Stop the Plasma session: `sudo systemctl stop display-manager`. Otherwise, the session overwrites the apply when it ends.
4. Run the install commands above.

</details>

## What the apply does

The scripts in `.chezmoiscripts/` handle what chezmoi can't do by copying files, mostly outside the home folder:

- rank the pacman mirrors, like "Rank mirrors" in [CachyOS Hello](https://wiki.cachyos.org/features/cachyos_hello/)
- install the packages
- install the tools that don't come from pacman: `posting`, `grip` and `specify-cli` with uv, `codex` and `openspec` with npm, and [Sober](https://sober.vinegarhq.org) from Flathub
- turn on the firewall, with SSH (22/tcp) and WireGuard (51820/udp) allowed in, plus the LACT and [profile-sync-daemon](https://github.com/graysky2/profile-sync-daemon) services
- install oh-my-posh with its upstream installer, the first time only
- make SDDM the login screen (recent CachyOS ISOs default to Plasma Login Manager) and theme it
- patch [Spotify](https://www.spotify.com) with [Spicetify](https://spicetify.app) (Text theme, Marketplace), even if you never opened Spotify
- install [Sine](https://github.com/CosmoCreeper/Sine) in [Zen](https://zen-browser.app) with the mods from `zen/sine-mods/`. After that, Sine keeps them updated.
- apply the Kanagawa Wave global theme once, if a Plasma session is running. An apply from a text console skips this step, and chezmoi does not retry it. In that case, log in to Plasma and run `plasma-apply-lookandfeel -a org.kanagawa-community.wave`. Plasma keeps the theme's settings in `~/.config/kdedefaults`, which chezmoi doesn't track.
- set the profile picture from `~/.face`
- on Carbon only (a Zephyrus G14 GA403UV, which never wakes from sleep): set up hibernation for when you close the lid on battery. This adds a swap file and keeps NVIDIA out of the initramfs.
- send system DNS through Cloudflare's [Oblivious DoH](https://developers.cloudflare.com/1.1.1.1/encryption/oblivious-dns-over-https/) with [dnscrypt-proxy](https://github.com/DNSCrypt/dnscrypt-proxy), and pin the fastest relay each time Proton VPN connects. The config and scripts for this are in `dnscrypt/`. If DNS stops working mid-session, reconnect Proton or run `sudo odoh-relay-rank`.

### Soulseek

Soulseek has its own repo, [slsk](https://github.com/sravioli/slsk). The first apply clones it into `~/source/slsk` and writes its settings to `~/.config/soulseek/settings`, but does not install it. To install it:

1. Put your music in `~/Music/lib`. The installer stops if this folder doesn't exist.
2. Run the installer:

   ```sh
   ~/source/slsk/install.sh
   ```

3. Log in with `pass-cli login`, then store the secrets:

   ```sh
   ~/.local/bin/soulseek-secrets --pass arr
   ```

4. Reconnect Proton VPN.

### Themes

Themes for delta, bat, btop, gitui and oh-my-posh come from [kanagawa-community](https://github.com/kanagawa-community) via `.chezmoiexternal.toml`, pinned to a tag or commit. To update one of these themes, change its pin there. The fish theme also comes from kanagawa-community, but fisher installs it from `dot_config/fish/fish_plugins`, without a pin.

## Customising

- Login screen preset (`kanagawa-dragon`, `kanagawa-lotus`): `preset=` in `.chezmoiscripts/run_onchange_after_set-sddm-theme.sh.tmpl`
- Prompt theme or options: `extends` and `var` in `dot_config/oh-my-posh/config.omp.json` (variants `wave`, `dragon`, `lotus`, `dynamic`)
- gitui theme: the `theme.ron` link in `dot_config/gitui/`

The fish config in `dot_config/fish/` is split by job:

- `conf.d/aliases.fish`: aliases
- `conf.d/path.fish`: PATH
- `conf.d/prompt.fish`: the prompt
- `conf.d/vi.fish`: vi mode. `jk` leaves insert mode. `ctrl-r` and `?` search history.
- `conf.d/surround.fish`: [nvim-surround](https://github.com/kylechui/nvim-surround) keys: `ds"`, `cs"'`, `ysiw)`, `yss(`, visual `S(`. Any punctuation works, and so do `t` for tags and `f` for calls.
- `functions/`: one file per function, autoloaded. `y` is the [yazi](https://yazi-rs.github.io) wrapper that changes to the directory you quit in.

`~/.local/bin` holds my own scripts:

- `system-upgrade`: updates packages, plugins, oh-my-posh and Spotify's patch in one run
- `game-ppt`: lowers the CPU power limit while a game runs. It only suits the G14.
- `rip-cd` and `rip-tag`: rip a CD with [whipper](https://github.com/whipper-team/whipper), and name the rip from the disc's CD-Text
- `playlist-local`: rebuilds a Spotify playlist from local files
- `met-wallpapers`: downloads ukiyo-e prints from The Met as wallpapers

## Keeping the repo in sync

After you change settings in KDE System Settings, copy them back to the repo:

```sh
chezmoi re-add
```

To save the Zen mods and settings that you changed in Sine, run:

```sh
rsync -a --delete --exclude '*.zip' ~/.config/zen/*.Default\ \(release\)/chrome/sine-mods/ ~/.local/share/chezmoi/zen/sine-mods/
~/.local/share/chezmoi/zen/export-prefs.sh
```

Close Zen before the next `chezmoi apply`, which applies the settings. These commands never save the API keys for Tidy Downloads' AI renaming.

## Releasing

[cocogitto](https://docs.cocogitto.io) calculates the version from the commit messages, tags the latest commit, and pushes `main` and the tag. Run it from a clean `main`:

```sh
cog bump --auto   # the first release: cog bump --version 1.0.0
```

The tag starts the `release` workflow, which publishes a GitHub release with the `cog changelog` notes.

## Testing

Install the packages that the tests need: chezmoi, podman for the container, and QEMU and UEFI firmware for the VM.

```sh
sudo pacman -S --needed chezmoi podman qemu-desktop edk2-ovmf
```

- `test/check.sh` (seconds): renders and syntax-checks every script, then applies the dotfiles into a temporary folder. It runs in [GitHub Actions](https://docs.github.com/actions) on every push and as my git pre-commit hook.
- `test/container.sh` (slow): runs a full apply as a new user in a CachyOS [podman](https://podman.io) container. It installs all packages except `cuda` and the AUR packages that take very long to compile. The container has no desktop.
- `test/vm.sh install`, then `test/vm.sh` (slowest): boots CachyOS in [QEMU](https://www.qemu.org) to check the desktop and login screen. `install` makes a base disk from the latest ISO. Each `test/vm.sh` run then boots a throwaway copy, so every run is a fresh install. Images go in `~/vms`, or in `VM_DIR` if you set it.

The VM sees the repo as the 9p share `dotfiles`. Mount it, then apply the dotfiles from a text console, as on a real machine:

```sh
sudo mount -t 9p -o trans=virtio,ro dotfiles /mnt
chezmoi init --apply --source /mnt
```
