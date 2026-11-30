# Pop-up alerts (replacing the always-visible panel)

> **Later changes** (this record is kept as originally decided): the package was renamed from `bateria_widget` to
> `oh_my_batteries`; an [installer](2026-11-28-installer.md), an English interface and
> [alert sounds](2026-11-30-alert-sounds.md) were added afterwards.

## Why
An always-visible panel clutters the screen. The goal is to **know before the battery runs out without having to
watch it**: alerts at key percentages, in a small pop-up that shows for a few seconds, never steals focus and goes
away. The project is open source: other people can use it and add devices.

## Decisions
- **Our own pop-up** (not the native Windows notification): keeps the iOS-style ring look, allows holding alerts
  during fullscreen and showing them afterwards, and doubles as the on-demand view.
  Rejected: native toast — Windows hides it during games and drops it into the notification center without showing it
  again; stock look; depends on each user's "Do not disturb" settings.
- **Levels**: 50% (a sense of the pace), 30% (charge when convenient), 15% (charge today), 5% (about to run out:
  critical, stays longer), and "charged" on reaching 100% on the cable. Each level fires once per cycle (re-armed
  when the battery rises 5 points above it). Devices with coarse resolution round the level up to their step
  (the mouse reports every 10%: 15→20, 5→10).
- **Fullscreen** (exclusive game, borderless window covering the monitor, fullscreen video): the alert is held and
  shown when fullscreen ends, with only the latest state of each device.
- **Position**: one of the 4 corners of the work area (never covering the taskbar), with a margin. Default:
  bottom right. Chosen from the tray menu and saved in `config.toml`.
- **On-demand view**: click the tray icon → pop-up with every device.
  (Windows doesn't reliably expose hover on tray icons; the tooltip still shows the percentage.)
- The fixed panel and mouse dragging were removed.
- **Size**: half of the previous panel.

## Structure (to scale)
- `bateria_widget/devices/<device>.py`: one file per device, implementing `devices/base.py` (`read()` for devices
  polled periodically, or `listen()` for those that report on their own). Explicit registry in `devices/__init__.py`.
- The core (alerts, pop-up, tray, fullscreen, estimates) knows nothing about any specific device.
- `config.toml` (read with `tomllib`, no new dependency) for levels, texts, durations, corner and margin.
- A generic `AGENTS.md` for any AI assistant.

## Out of scope
Settings window, `.exe` installer, devices beyond the current two, English interface.
