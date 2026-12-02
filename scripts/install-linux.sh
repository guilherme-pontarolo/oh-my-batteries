#!/bin/sh
# Installs (or upgrades) Oh My Batteries for the current user on Linux. Safe to run again to upgrade.
#   wget -qO- https://raw.githubusercontent.com/guilherme-pontarolo/oh-my-batteries/main/scripts/install-linux.sh | sh
#   sh scripts/install-linux.sh        (from a copy of the repository: installs that copy)
# What it does:
#   1. Downloads the latest release from GitHub (OMB_REF=<tag, branch or commit> picks another version).
#   2. On Debian/Ubuntu, installs the system packages it needs with apt (asks for your password).
#   3. Installs the app with pipx into ~/.local (command: oh-my-batteries).
#   4. Adds it to the applications menu (~/.local/share/applications).
#   5. Installs a udev rule so your user can read the devices without root, then reloads udev.
set -eu

GITHUB=guilherme-pontarolo/oh-my-batteries
RULE=70-oh-my-batteries.rules
# python3-tk: pop-up; python3-gi + AppIndicator: tray icon with a menu; x11-utils (xprop) and
# x11-xserver-utils (xrandr): fullscreen and screen corners
APT_PACKAGES="python3 python3-venv python3-tk python3-gi gir1.2-ayatanaappindicator3-0.1 pipx x11-utils x11-xserver-utils"

say() { printf '\n==> %s\n' "$*"; }

fetch() {  # URL to stdout
    if command -v curl >/dev/null 2>&1; then curl -fsSL "$1"; else wget -qO- "$1"; fi
}

download() {  # sets REPO to a temporary copy of the app, deleted on exit
    ref=${OMB_REF:-$(fetch "https://api.github.com/repos/$GITHUB/releases/latest" |
        sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p')}
    [ -n "$ref" ] || { echo "Could not find the latest release on GitHub. Check your connection and try again." >&2; exit 1; }
    say "Downloading Oh My Batteries ($ref)"
    REPO=$(mktemp -d)
    trap 'rm -rf "$REPO"' EXIT
    fetch "https://github.com/$GITHUB/archive/$ref.tar.gz" > "$REPO/app.tar.gz" ||
        { echo "Could not download version $ref." >&2; exit 1; }
    tar -xzf "$REPO/app.tar.gz" -C "$REPO" --strip-components=1
    [ -f "$REPO/packaging/linux/$RULE" ] || { echo "Version $ref does not support Linux." >&2; exit 1; }
}

# Everything runs from main(), called on the last line: when piped into sh, nothing starts until the whole script
# has arrived, and no command can swallow the rest of it from stdin.
main() {
case $0 in
    *install-linux.sh) REPO=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd) ;;
    *) download ;;
esac

if command -v apt-get >/dev/null 2>&1; then
    say "Installing system packages: $APT_PACKAGES"
    sudo apt-get update
    # shellcheck disable=SC2086  # the package list is meant to split into words
    sudo apt-get install -y $APT_PACKAGES
    # Sounds need any one of these players (desktops usually have one); without it the app just stays silent
    if ! command -v paplay >/dev/null 2>&1 && ! command -v pw-play >/dev/null 2>&1 && ! command -v aplay >/dev/null 2>&1; then
        say "Installing a sound player: pulseaudio-utils"
        sudo apt-get install -y pulseaudio-utils ||
            echo "Could not install pulseaudio-utils: alerts will have no sound until paplay, pw-play or aplay exists." >&2
    fi
else
    say "Not a Debian/Ubuntu system: install the equivalents of these packages yourself, then run this again:"
    echo "    $APT_PACKAGES"
    echo "    and, for sounds, one of: paplay, pw-play, aplay"
    command -v pipx >/dev/null 2>&1 || { echo "pipx not found." >&2; exit 1; }
fi

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    echo "Python 3.11 or newer is required (found $(python3 --version 2>&1))." >&2
    exit 1
fi

say "Installing the app with pipx"
# --system-site-packages: the tray menu needs the system's PyGObject (python3-gi)
# --force-reinstall: but everything else comes from PyPI, never an older or stripped-down system copy
pipx install --force --system-site-packages --pip-args=--force-reinstall "$REPO"
pipx ensurepath >/dev/null 2>&1 || true

say "Adding it to the applications menu"
BIN=$(pipx environment --value PIPX_BIN_DIR 2>/dev/null) || BIN=$HOME/.local/bin
DATA=${XDG_DATA_HOME:-$HOME/.local/share}
mkdir -p "$DATA/applications" "$DATA/icons/hicolor/256x256/apps"
install -m 0644 "$REPO/assets/icon.png" "$DATA/icons/hicolor/256x256/apps/oh-my-batteries.png"
cat > "$DATA/applications/oh-my-batteries.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Oh My Batteries
Comment=Battery alerts for wireless peripherals
Comment[pt]=Avisos de bateria para periféricos sem fio
Exec="$BIN/oh-my-batteries"
Icon=$DATA/icons/hicolor/256x256/apps/oh-my-batteries.png
Terminal=false
Categories=Utility;
EOF

say "Installing the udev rule (/etc/udev/rules.d/$RULE)"
sudo install -m 0644 "$REPO/packaging/linux/$RULE" "/etc/udev/rules.d/$RULE"
sudo udevadm control --reload
sudo udevadm trigger --subsystem-match=hidraw

say "Done."
echo "Unplug and plug back the receivers/cables, then open Oh My Batteries from the applications menu."
echo "To start it with every login, use \"Start at login\" in the tray menu."
}

main
