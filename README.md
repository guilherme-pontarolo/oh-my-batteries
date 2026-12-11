<div align="center">

<img src="assets/icon.png" width="96" alt="">

# Oh My Batteries

**Battery alerts for your wireless mouse and headset on Windows and Linux — no vendor software needed.**

A tiny tray app that reads your peripherals' battery straight from USB
and lets you know at the moments that matter, with a discreet iOS-style pop-up.

![Alert pop-up and device summary](docs/aviso.png)

[**⬇ Download for Windows**](../../releases/latest) · [**Install on Linux**](#linux) · [Português](README.pt-BR.md)

</div>

---

## ✨ Features

- **Timely alerts** at 50%, 30%, 15% and 5% — each one once per battery cycle — plus one when charging is done.
- **Never in your way**: a small pop-up appears in a screen corner for a few seconds and fades out.
  It never steals focus; click it to dismiss.
- **Game-aware**: while a game or video is fullscreen, alerts wait and show up once you're out.
- **Ring icons in the tray**, one per device. Click for a quick look at every device; hover (on Linux, open the menu) for the exact
  percentage and an estimate (*full in ~40 min*, *lasts ~3 days*) learned from your own usage.
- **English and Portuguese**, following your system language.
- No vendor software, no account, no network, no telemetry.

## 🎧 Supported devices

| Device | Connection | Battery | Charging status |
|---|---|:---:|:---:|
| Redragon M711-PRO (mouse) | 2.4 GHz receiver or cable | ✅ (10% steps) | ✅ |
| MCHOSE V9 Pro (headset) | 2.4 GHz receiver and/or USB cable | ✅ (10% steps) | ✅ (when charging from the PC) |

Your device isn't listed? See [My device doesn't show up](#-my-device-doesnt-show-up).

## 📥 Install

### Windows

1. Download **`OhMyBatteries-Setup-<version>.exe`** from the [latest release](../../releases/latest).
2. Open it. Windows may show a blue **"Windows protected your PC"** screen, because the installer isn't
   code-signed (signing costs money for a free project). Click **More info → Run anyway**.
3. Pick the language, choose **where alerts should appear** (bottom right is the default), keep
   **Start with Windows** ticked, and click **Install**.
4. Done. The ring icons appear in the tray, next to the clock. If you don't see them, click the **^** arrow and
   drag them onto the taskbar.

No administrator rights are needed. The app installs only for your user.

**Uninstall:** Windows Settings → *Apps → Installed apps* → **Oh My Batteries** → *Uninstall*.
You'll be asked whether to also delete your settings and battery history.

### Linux

Tested on **Ubuntu 24.04 with an X11 session**. It needs Python 3.11 or newer, so Ubuntu 22.04 is too old.

1. Open a terminal (**Ctrl+Alt+T**), paste this command and press Enter:

   ```sh
   wget -qO- https://raw.githubusercontent.com/guilherme-pontarolo/oh-my-batteries/main/scripts/install-linux.sh | sh
   ```

2. Type your password when asked. It is needed to install a few system packages with `apt` and a udev rule that lets
   your user read the supported devices without root. The app itself is installed only for your user, with `pipx`.
3. Unplug and plug back the receivers.
4. Open **Oh My Batteries** from the applications menu. The ring icons appear in the top bar.
5. To start it with your session, click a ring icon and tick **Start at login**.

- **Update:** quit the app and run the same command again.
- **Prefer to read it first?** The script is [`scripts/install-linux.sh`](scripts/install-linux.sh). It also runs from a
  copy of the repository (`sh scripts/install-linux.sh`) and then installs that copy.
- **Other distributions:** the script lists the packages it needs; install their equivalents and run it again.
  On GNOME without Ubuntu's extensions, tray icons need the *AppIndicator* extension.
- **Wayland:** not tested. Alerts aren't held back by fullscreen apps that run natively on Wayland.

**Uninstall:** untick **Start at login**, quit the app, then:

```sh
pipx uninstall oh-my-batteries
rm ~/.local/share/applications/oh-my-batteries.desktop ~/.local/share/icons/hicolor/256x256/apps/oh-my-batteries.png
sudo rm /etc/udev/rules.d/70-oh-my-batteries.rules
rm -r ~/.config/oh-my-batteries      # settings and battery history (optional)
```

## 🖱️ Using it

| Action | What happens |
|---|---|
| **Click** a tray icon | Pop-up with every device |
| **Hover** a tray icon | Exact percentage + time estimate |
| **Right-click** a tray icon | Menu: alert position, test alert, refresh, open settings, start with Windows, quit |
| **Click** the pop-up | Dismisses it |

On Linux, clicking a tray icon opens the menu. Its first line has the percentage and the time estimate, and
**Show batteries** opens the pop-up.

Ring colors: green above 30%, yellow from 30% to 16%, red at 15% or below. A ⚡ bolt means charging;
an empty grey ring means the device is off or out of range.

## ⚙️ Configuration

Right-click a tray icon → **Open settings**. It opens `config.toml` (in `%APPDATA%\oh-my-batteries\`, or
`~/.config/oh-my-batteries/` on Linux) in your text editor. **Changes apply automatically when you save**; if the file has a typo, the app keeps the previous settings
until you fix it.

| Option | Default | What it does |
|---|---|---|
| `language` | `"auto"` | `"auto"` follows the system; or `"en"` / `"pt"` |
| `poll_interval` | `60` | Seconds between reads for devices that must be asked (the mouse) |
| `alert_when_charged` | `true` | Alert when a device finishes charging |
| `[popup] corner` | `"bottom-right"` | `bottom-right`, `bottom-left`, `top-right` or `top-left` (also in the tray menu) |
| `[popup] margin` | `16` | Distance from the screen edges, in pixels. The taskbar is never covered |
| `[popup] duration` | `5` | Seconds a normal alert stays on screen |
| `[popup] critical_duration` | `10` | Seconds a critical alert (5%) stays on screen |
| `[popup] hold_while_fullscreen` | `true` | Hold alerts during fullscreen games/videos and show them afterwards |
| `[sound] enabled` | `true` | Play a short sound when an alert pops up (also in the tray menu) |
| `[sound] low` | `""` | Your own `.wav` for the 50/30/15% alerts. Use single quotes for Windows paths: `'C:\Sounds\low.wav'` |
| `[sound] critical` | `""` | Your own `.wav` for critical alerts |
| `[sound] charged` | `""` | Your own `.wav` for the fully charged alert |
| `[[alert]] level` | 50, 30, 15, 5 | Battery levels (%) that trigger an alert. Add or remove `[[alert]]` blocks freely |
| `[[alert]] text` | translated | Optional custom message for that level |
| `[[alert]] critical` | `true` on 5% | Critical alerts stay longer on screen |
| `[devices] <id>` | `true` | Turn a device off (`false`) if you don't own it |

**Examples**

```toml
# Only warn at 20% and 5%, with my own text
[[alert]]
level = 20
text = "Charge it tonight"

[[alert]]
level = 5
critical = true
```

```toml
# I only have the headset
[devices]
redragon_m711 = false
mchose_v9pro = true
```

Devices that only report in steps round the levels up: the mouse reports every 10%, so 15 → 20 and 5 → 10.

## ❓ My device doesn't show up

- Make sure the device is **on** and its receiver/cable is plugged in. The headset only reports its battery when it
  connects or the level changes: turn it off and on once.
- Other units of the same model may use a different USB ID. Please [open an issue](../../issues) with your device's
  name and its **VID:PID** (Device Manager → the device → *Details* → *Hardware Ids*, e.g. `VID_25A7&PID_FA07`; on Linux, `lsusb`).
- On Linux, unplug and plug back the receiver after installing: that is when your user gets permission to read it.
  `oh-my-batteries --test` in a terminal shows what the app can read.
- **Your model isn't supported at all?** You can record what's needed in about 30 minutes, without writing code:
  follow [Help add your device](docs/add-a-device.md) and send it in a
  [New device issue](../../issues/new?template=new-device.yml).
- Want to add a new device yourself? See [Contributing](#-contributing).

## 🧩 Contributing

Each device is a single file in [`oh_my_batteries/devices/`](oh_my_batteries/devices). The rest of the app
(alerts, pop-up, tray, fullscreen detection, estimates) doesn't change. The step-by-step guide, including how to
discover a device's battery protocol with Wireshark, is in [AGENTS.md](AGENTS.md). It is written for people and
AI coding assistants alike. Don't code? You can still help: [record your device](docs/add-a-device.md) and open a
[New device issue](../../issues/new?template=new-device.yml).

**Run from source** (Python 3.11+):

```bat
py -m pip install -r requirements.txt
pyw run.pyw                      :: the app, without a console
py -m oh_my_batteries --test     :: read the devices once
py -m unittest discover tests    :: tests (no hardware needed)
```

On Linux, use `python3` instead of `py`/`pyw`.

**Build the installer**: `py -m pip install -r requirements-dev.txt`, install [Inno Setup 6](https://jrsoftware.org/isinfo.php),
then run `scripts\build.ps1`. Output: `installer\Output\OhMyBatteries-Setup-<version>.exe`.
Pushing a `v<version>` tag builds it on GitHub Actions and attaches it to a release.

**Translations** live in [`oh_my_batteries/i18n.py`](oh_my_batteries/i18n.py): copy the `EN` dictionary, translate it
and register it in `STRINGS`.

## 🔍 How it works

Wireless receivers expose vendor-specific HID collections. The battery messages were found by recording the USB
traffic of each vendor's own software, and are documented at the top of each device module. Only messages
observed from the official software are sent to the devices.

## 📄 License

[MIT](LICENSE)
