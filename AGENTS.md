# AGENTS.md — Oh My Batteries

Guide for AI coding assistants (and humans) working on this project.

## What it is
A **Windows** tray app that reads the battery of wireless peripherals directly over USB HID (no vendor software)
and alerts at key levels with a discreet iOS-style pop-up. Python 3.11+, dependencies in `requirements.txt`
(`hidapi`, `pystray`, `pillow`; `tkinter` ships with Python).

## Code map
| Path | Role |
|---|---|
| `run.pyw` | console-less launcher when running from source (also the PyInstaller entry point) |
| `oh_my_batteries/app.py` | wires everything: one thread per device, tray icons, menu |
| `oh_my_batteries/devices/` | **one file per device** + `base.py` (interface) + `__init__.py` (`ALL` registry) |
| `oh_my_batteries/alerts.py` | when to alert (pure logic, unit-tested) |
| `oh_my_batteries/popup.py` | pop-up window (tkinter), alert queue, holding alerts during fullscreen |
| `oh_my_batteries/render.py` | ring drawing, device glyphs (`GLYPHS`) and the pop-up card |
| `oh_my_batteries/winutil.py` | Windows calls via `ctypes` (fullscreen, work area, no-focus windows) |
| `oh_my_batteries/i18n.py` | translations (`en`, `pt`) and language detection |
| `oh_my_batteries/state.py` | `state.json`: last reading, alerts already fired, learned charge/discharge rates |
| `oh_my_batteries/config.py` | loads the user `config.toml` over defaults; watches it for changes |
| `oh_my_batteries/default_config.toml` | template copied to the user dir on first run |
| `oh_my_batteries/paths.py` | where files live (`%APPDATA%\oh-my-batteries`, `OMB_HOME` overrides) and legacy migration |
| `oh_my_batteries/startup.py` | "Start with Windows" (`HKCU\...\Run` value `OhMyBatteries`) and the corner picked in the installer |
| `oh-my-batteries.spec`, `scripts/` | PyInstaller build (`scripts/build.ps1`) and icon generation |
| `installer/oh-my-batteries.iss` | Inno Setup installer (per-user, EN/PT, corner page) |
| `.github/workflows/release.yml` | builds and publishes the installer on `v*` tags |
| `docs/design/` | design decisions and their rationale |

User data — `config.toml`, `state.json`, `headset_events.log` — lives in `%APPDATA%\oh-my-batteries\`, never in the repo.

## Run and test
```bat
py -m pip install -r requirements.txt
py -m oh_my_batteries            :: with a console (shows errors)
pyw run.pyw                     :: without a console
py -m oh_my_batteries --test     :: reads "poll" devices once and exits
py -m unittest discover tests   :: tests (no hardware or Windows needed)
```
Build: `py -m pip install -r requirements-dev.txt`, Inno Setup 6, then `scripts\build.ps1`.
Release: bump `__version__` in `oh_my_batteries/__init__.py`, push tag `v<version>`.
Only one instance runs at a time (named mutex); a second launch waits up to 10 s and exits.
Saving `config.toml` restarts the app automatically (invalid files are ignored until fixed).

## Adding a device
1. **Find the protocol.** With Wireshark + USBPcap, record USB traffic while the official software shows the battery
   (ideally at two different levels, and with/without the cable). Look for the message whose value changes with the
   battery. Some devices answer a request (feature/output report); others report on their own (input report).
   If the official software is an Electron app, the JavaScript under `resources/app` may reveal the protocol.
2. **Create `oh_my_batteries/devices/<vendor>_<model>.py`** with a `Device` subclass (`devices/base.py`):
   - `id` (stable: it's the key in `config.toml` and `state.json`), `name`, `glyph`, `step` (resolution in %),
   - `mode = "poll"` + `read()` returning `Reading(pct, charging)` or `None`, **or**
   - `mode = "listen"` + `listen(on_reading, on_offline, stop)` that blocks while listening.
   Document the protocol in the module docstring (VID:PID, interface, usage page, bytes) — see the existing two.
3. **Register** the class in `ALL` in `devices/__init__.py` and add `<id> = true` under `[devices]` in
   `oh_my_batteries/default_config.toml`.
4. If it needs another drawing, add a function to `render.GLYPHS` (signature `(draw, cx, cy, size, color, width)`).
5. Update the device tables in `README.md` and `README.pt-BR.md`.

**Never send guessed HID commands** to a device: a wrong command can change settings or put it into firmware-update
mode. Only replay what the official software sends.

## Conventions
- All user-facing text goes through `i18n.t()`; add every new key to **both** `EN` and `PT`.
- Code identifiers and config keys in English. Some older comments/docstrings are in Portuguese; new ones may be
  in English.
- The core must not know device specifics: everything device-specific lives in `devices/`.
- No network calls. No new dependency without a strong reason (prefer the standard library).
- Hardware-independent logic goes into pure modules with tests in `tests/`.
- Device threads must never crash the app: catch exceptions in the loop and show them in the tooltip.
- The pop-up must never steal focus nor sit on top of fullscreen games (see `popup.py` / `winutil.py`).
