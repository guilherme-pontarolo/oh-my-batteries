"""Writes the built-in alert sounds to oh_my_batteries/sounds/. Tweak the notes here and run it again."""
import math
import os
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "oh_my_batteries", "sounds")
RATE = 44100
PEAK = 10 ** (-3.5 / 20)  # a bit under -3 dBFS
ATTACK = 0.005
RELEASE = 0.03  # final fade so a note never ends with a click
HARMONIC = 0.15  # quiet 2nd harmonic: bell-like colour

E6, B6 = 1318.5, 1975.5
A5, F5, D5 = 880.0, 698.5, 587.3
C6, G6 = 1046.5, 1568.0

# name -> list of (start in seconds, frequency, length in seconds)
PHRASE = [(0.0, A5, 0.25), (0.14, F5, 0.25), (0.28, D5, 0.30)]
SECOND = 0.28 + 0.30 + 0.25  # start of the repetition: after the phrase plus a gap
SOUNDS = {
    "low": [(0.0, E6, 0.25), (0.12, B6, 0.28)],
    "critical": PHRASE + [(SECOND + start, freq, length) for start, freq, length in PHRASE],
    "charged": [(0.0, C6, 0.18), (0.09, E6, 0.18), (0.18, G6, 0.35)],
}


def render(notes):
    out = [0.0] * int(RATE * max(start + length for start, _f, length in notes))
    for start, freq, length in notes:
        first, count = int(RATE * start), int(RATE * length)
        for i in range(min(count, len(out) - first)):
            t = i / RATE
            envelope = min(1.0, t / ATTACK) * math.exp(-5.0 * t / length) * min(1.0, (count - 1 - i) / (RATE * RELEASE))
            phase = 2 * math.pi * freq * t
            out[first + i] += envelope * (math.sin(phase) + HARMONIC * math.sin(2 * phase))
    scale = PEAK / max(map(abs, out))
    return [round(v * scale * 32767) for v in out]


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, notes in SOUNDS.items():
        samples = render(notes)
        path = os.path.join(OUT, f"{name}.wav")
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        print(f"{path}  {len(samples) / RATE:.2f} s")


if __name__ == "__main__":
    main()
