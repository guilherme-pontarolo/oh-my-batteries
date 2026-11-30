# Alert sounds

## Why
Two reasons: to give the app some **personality** and to get alerts **noticed** when attention is elsewhere
(the pop-up is discreet and goes away on its own).

## Options considered
- **Windows system sounds** (`Notification.Default` etc.): no files, but generic — exactly the sound people learn to
  ignore. Rejected.
- **Our own bundled sounds (`.wav`)** — chosen: recognisable as "the battery", with a distinct tone for critical.
- **Synthesizing in memory at runtime**: `winsound` can't play `SND_MEMORY` asynchronously (it would block the tk
  thread). Rejected.

## Decisions
- Three original sounds synthesized by `scripts/make_sounds.py` (standard library only), committed in
  `oh_my_batteries/sounds/` and bundled into the build by the `.spec`:
  - `low.wav` — two-note chime (~0.85 s), regular levels;
  - `critical.wav` — three descending notes, twice (~1.5 s), critical level;
  - `charged.wav` — rising notes (~1 s), finished charging.
- Soft voice (marimba/glass-like): rounded attack, mid register, faint echo and low volume (peak between -12 and
  -16 dBFS). The first version, higher and louder, sounded harsh.
- Plays **when the alert pop-up appears** — if the alert was held during fullscreen, the sound waits with it.
  The on-demand view is silent. Several alerts at once play only the most important (critical > low > charged).
- `winsound.PlaySound(file, SND_FILENAME | SND_ASYNC | SND_NODEFAULT)` in `sound.py`; any error is ignored.
- Config `[sound]`: `enabled = true`; optional `low`, `critical`, `charged` with the path to your own `.wav`.
  The "Sounds" (✓) tray menu item rewrites only the `enabled` line. "Test alert" plays the low-battery sound.
- `Alert` gained `charged: bool` to tell the "charged" alert apart; picking the sound is a pure, tested function.

## Out of scope
Volume control (`winsound` has none) and per-device sounds.
