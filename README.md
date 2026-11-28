<div align="center">

# 🔋 bateria-widget

**Battery alerts for your wireless peripherals on Windows — without keeping the vendor app open.**

A tiny tray app that reads the battery of your wireless mouse and headset straight from USB,
and lets you know at the moments that matter with a discreet iOS-style pop-up.

![Alert pop-up and device summary](docs/aviso.png)

[Português](README.pt-BR.md) · English

</div>

---

## ✨ Features

- **Timely alerts** at 50%, 30%, 15% and 5% — each one fires once per battery cycle — plus one when charging is done.
- **Never in your way**: a small pop-up shows up in a screen corner for a few seconds and fades out.
  It never steals focus; click it to dismiss.
- **Game-aware**: while a game or video is fullscreen, alerts are held back and shown once you're out.
  If several pile up, you only see the latest state of each device.
- **Ring icons in the tray**, one per device. Click to see every device at a glance; hover for the exact
  percentage and a time estimate (*full in ~40 min*, *lasts ~3 days*), learned from your own usage.
- **Pick any of the four corners** from the tray menu. The taskbar is never covered.
- **English and Portuguese**, following your Windows language (or set it yourself).
- Fully configurable in a plain [`config.toml`](config.toml): levels, texts, duration, corner, margin.
- No vendor software, no network, no telemetry.

## 🎧 Supported devices

| Device | Connection | Battery | Charging status |
|---|---|:---:|:---:|
| Redragon M711-PRO (mouse) | 2.4 GHz receiver or cable | ✅ (10% steps) | ✅ |
| MCHOSE V9 Pro (headset) | 2.4 GHz receiver and/or USB cable | ✅ (1% steps) | ✅ (when charging from the PC) |

Want yours here? See [Adding a device](#-adding-a-device).

## 🚀 Getting started

Requires **Windows 10/11** and **Python 3.11+**.

```bat
git clone https://github.com/<your-user>/bateria-widget.git
cd bateria-widget
py -m pip install -r requirements.txt
pyw iniciar.pyw
```

Then right-click a tray icon and tick **Start with Windows**.

| Command | What it does |
|---|---|
| `pyw iniciar.pyw` | Runs the app without a console window |
| `py -m bateria_widget` | Runs with a console (useful to see errors) |
| `py -m bateria_widget --test` | Reads the devices once and exits |
| `py -m unittest discover tests` | Runs the test suite (no hardware needed) |

## ⚙️ Configuration

Open it from the tray menu (**Open settings**) or edit [`config.toml`](config.toml) directly — changes apply automatically when you save.

```toml
language = "auto"            # "auto", "en" or "pt"

[popup]
corner = "bottom-right"      # bottom-right | bottom-left | top-right | top-left
duration = 5                 # seconds on screen
hold_while_fullscreen = true

[[alert]]
level = 15
text = "Charge it tonight"   # optional — omit to use the translated default
```

Devices that only report in steps round the levels up (the mouse reports every 10%, so 15 → 20 and 5 → 10).

## 🧩 Adding a device

Each device is a single file in [`bateria_widget/devices/`](bateria_widget/devices) implementing a small interface:
either `read()` for devices you have to ask, or `listen()` for devices that report on their own.
The rest of the app (alerts, pop-up, tray, fullscreen detection, estimates) doesn't need to change.

The step-by-step guide, including how to reverse-engineer a device's battery protocol with Wireshark,
is in [AGENTS.md](AGENTS.md). It is written for humans and AI coding assistants alike.

## 🔍 How it works

Wireless receivers expose vendor-specific HID collections. By recording the USB traffic of each vendor's
software, the battery messages were identified and are documented at the top of each device module:

- **Redragon M711-PRO** answers a 17-byte feature report (`08 04 …`) with level (0–10) and charging flag.
- **MCHOSE V9 Pro** doesn't answer queries — it pushes `55 65 <percent> <status>` through the receiver when it connects or
  the level changes, and every ~10 s through its USB cable while charging (`status` 02 = battery, 03 = charging).

Only messages observed from the official software are sent to the devices.

## 🌍 Translations

Strings live in [`bateria_widget/i18n.py`](bateria_widget/i18n.py). To add a language, copy the `EN` dictionary,
translate the values and register it in `STRINGS`.

## 📄 License

[MIT](LICENSE)
