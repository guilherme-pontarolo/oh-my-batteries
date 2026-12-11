# Help add your device

[Português](add-a-device.pt-BR.md)

Oh My Batteries reads the battery straight from USB, so every device needs its own "dictionary": which message
carries the battery, and in which byte. That can only be learned from a device in hand. If yours isn't supported,
you can record that information in about 30 minutes, without writing any code, and send it in an issue.

You need: a **Windows** PC, the device, and its **official software** (the vendor's app that shows the battery).
Most vendor software only exists for Windows; if yours runs on Linux, see [On Linux](#on-linux) at the end.

## 1. Note down the basics

1. **Model**: the exact name on the box or under the device (e.g. *Redragon M711-PRO*).
2. **VID:PID**: open **Device Manager**, find the device (or its receiver) under *Human Interface Devices* or
   *Sound, video and game controllers*, right-click → **Properties** → **Details** → **Hardware Ids**.
   You'll see something like `USB\VID_25A7&PID_FA07`: the VID:PID is `25A7:FA07`.
   Do it for each way it connects: receiver, cable, dock. Each one usually has its own VID:PID.
3. **Official software**: name and version (usually in *Help* or *About*).
4. **Is it an Electron app?** Open the folder where it's installed (right-click the shortcut → *Open file location*).
   If there is a `resources` folder with an `app.asar` file or an `app` folder inside, say so in the issue: the code
   there often reveals the protocol.

## 2. Install Wireshark with USBPcap

1. Download Wireshark from [wireshark.org](https://www.wireshark.org/download.html) (Windows x64 installer).
2. During installation, on the components page, **tick "USBPcap"** (it isn't ticked by default) and accept its
   own installer when it pops up.
3. **Restart Windows.** USBPcap only works after a restart.
4. Open Wireshark. The interface list now shows `USBPcap1`, `USBPcap2`… One per USB controller.

## 3. Choose only your device (privacy)

> **Important:** USBPcap records everything on the USB controller you pick, including your **keyboard** if it's
> plugged into the same controller. A careless capture can contain what you typed, passwords included.
> Choose only your device below, and **don't type anything** while recording.

1. In Wireshark, click the **gear icon** next to a `USBPcapN` interface. A list of the devices on that controller
   opens.
2. Find yours. If you aren't sure which one it is, unplug the receiver/cable, close and reopen the list: the entry
   that disappeared is yours. If it isn't under `USBPcap1`, try the gear of `USBPcap2`, and so on.
3. **Untick "Capture from all devices connected"** and tick only your device. Also tick
   **"Inject already connected devices descriptors into capture data"** (it tells us how the device is organized).
4. Click **Start**.

## 4. Record

Record **one file per situation**. For each one, write down the time and the battery % the official software shows.

| File | What to do while recording (about 2–3 minutes each) |
|---|---|
| `level-a.pcapng` | Open the official software, go to the screen that shows the battery and leave it there. Write down the %. |
| `level-b.pcapng` | Same thing, **at a different battery level** (another day, or after using it for a few hours). The difference between the two files is what reveals the battery byte. |
| `cable.pcapng` | If it charges over USB: plug the cable in with the software open. Write down whether it shows "charging". |
| `connect.pcapng` | With the software **closed**: turn the device off, start recording, turn it on, wait one minute. This shows whether it reports the battery on its own. |

To stop and save: the red **Stop** square, then **File → Save As**, format `pcapng`.

If something in the official software changes a setting (lighting, DPI, equalizer…), **don't touch it** while
recording: we only want the battery messages.

## 5. Optional: how the level moves over time

Some devices only report in steps (10%, 20%…) and flip back and forth between two values near a step. Knowing that
avoids repeated alerts. If you can, leave the device in use for an afternoon with the official software open and
write down, from time to time, the time and the % it shows. A list like `14:02 70%`, `15:30 60%`, `15:34 70%` helps a lot.

## 6. Open the issue

1. Put the `.pcapng` files in a **.zip** (GitHub doesn't accept `.pcapng` directly).
2. Open a [**New device** issue](../../../issues/new?template=new-device.yml) and fill in the form, attaching the zip.

The captures are public in the issue. If you followed step 3, they contain only your device's traffic.

## On Linux

Linux uses `usbmon` instead of USBPcap, and it can't pick a single device, only a whole bus:

```bash
sudo modprobe usbmon
lsusb                 # e.g. "Bus 003 Device 007: ID 25a7:fa07 ..." -> bus 3, device 7
sudo wireshark        # record on usbmon3 (the bus number above)
```

Before saving, type `usb.device_address == 7` (your device number) in the filter bar, then **File → Export Specified
Packets → Displayed** so the file holds only your device's traffic.
