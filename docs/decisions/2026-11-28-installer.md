# Installer and rename to "Oh My Batteries"

## Why
Today, installing requires Python, pip and the command line — a non-technical user can't do it.
Goal: download one `setup.exe`, click Next, and the tray icon shows up. Also rename the project to something
memorable (`oh-my-batteries`, a nod to oh-my-zsh: a core plus community-contributed devices).

## Decisions
- **Name**: repo `oh-my-batteries`; app "Oh My Batteries"; Python package `oh_my_batteries`.
  Searchability comes from the repo description, topics and the device list in the README.
- **Packaging**: PyInstaller in *one-folder* mode (fewer antivirus false positives than one-file), windowed,
  with an `.ico` generated from the ring icon.
- **Installer**: Inno Setup, **per-user install** (no admin prompt) into `%LOCALAPPDATA%\Programs\Oh My Batteries`.
  - Languages: English and Portuguese (Brazil).
  - "Start with Windows" checkbox, checked by default.
  - **One custom page: alert corner** (4 options, default bottom-right).
  - "Launch Oh My Batteries" at the end.
  - Uninstall via Windows "Installed apps"; asks whether to also delete settings/history (default: keep).
- **User data** moves to `%APPDATA%\oh-my-batteries\` (`config.toml`, `state.json`, `headset_events.log`), because
  the install folder is not meant to be written. On first run the default `config.toml` (shipped with the app) is
  copied there. Same location when running from source, so both behave the same.
- **Start with Windows** uses the `HKCU\...\Run` registry value (works for the `.exe` and from source); the tray
  menu toggle and the installer checkbox write the same value. The old Startup-folder `.vbs` is removed if found.
- **Releases**: a GitHub Actions workflow builds the app and the installer on Windows when a `v*` tag is pushed and
  attaches `OhMyBatteries-Setup-<version>.exe` to the GitHub Release.
- **No code signing** for now: the README explains the SmartScreen "More info → Run anyway" step.
- **README** (EN + PT): end-user install steps first (download, SmartScreen, first run), then a full
  **Configuration** section (opening it from the tray, every option, examples), then the developer section.

## Out of scope
Code signing, auto-update, winget/Scoop packages, installer pages for alert levels or devices.

## Risks
- Unsigned installer → SmartScreen warning; some antivirus may flag PyInstaller builds.
- The installer can only be fully tested on a clean Windows (no Python); locally we test build + install + uninstall.
