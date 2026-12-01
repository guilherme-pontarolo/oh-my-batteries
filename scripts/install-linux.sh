#!/bin/sh
# Installs (or upgrades) Oh My Batteries for the current user on Linux.
#   sh scripts/install-linux.sh        (run from the repository folder; safe to run again to upgrade)
# What it does:
#   1. On Debian/Ubuntu, installs the system packages it needs with apt (asks for your password).
#   2. Installs the app with pipx into ~/.local (command: oh-my-batteries).
#   3. Installs a udev rule so your user can read the devices without root, then reloads udev.
set -eu

REPO=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
RULE=99-oh-my-batteries.rules
# python3-tk: pop-up; python3-gi + AppIndicator: tray icon with a menu; x11-utils (xprop) and
# x11-xserver-utils (xrandr): fullscreen and screen corners; pulseaudio-utils (paplay): sounds
APT_PACKAGES="python3 python3-venv python3-tk python3-gi gir1.2-ayatanaappindicator3-0.1 pipx x11-utils x11-xserver-utils pulseaudio-utils"

say() { printf '\n==> %s\n' "$*"; }

if command -v apt-get >/dev/null 2>&1; then
    say "Installing system packages: $APT_PACKAGES"
    sudo apt-get update
    # shellcheck disable=SC2086  # the package list is meant to split into words
    sudo apt-get install -y $APT_PACKAGES
else
    say "Not a Debian/Ubuntu system: install the equivalents of these packages yourself, then run this again:"
    echo "    $APT_PACKAGES"
    command -v pipx >/dev/null 2>&1 || { echo "pipx not found." >&2; exit 1; }
fi

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    echo "Python 3.11 or newer is required (found $(python3 --version 2>&1))." >&2
    exit 1
fi

say "Installing the app with pipx"
# --system-site-packages: the tray menu needs the system's PyGObject (python3-gi)
pipx install --force --system-site-packages "$REPO"
pipx ensurepath >/dev/null 2>&1 || true

say "Installing the udev rule (/etc/udev/rules.d/$RULE)"
sudo install -m 0644 "$REPO/packaging/linux/$RULE" "/etc/udev/rules.d/$RULE"
sudo udevadm control --reload
sudo udevadm trigger --subsystem-match=hidraw

say "Done."
echo "Unplug and plug back the receivers/cables, then start the app: oh-my-batteries"
echo "To start it with every login, use \"Start at login\" in the tray menu."
