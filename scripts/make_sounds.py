"""Writes the built-in alert sounds to oh_my_batteries/sounds/. Tweak the notes here and run it again.

The voice is a soft mallet (marimba/glass-like): rounded attack, overtones that fade quickly and a faint echo.
"""
import math
import os
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "oh_my_batteries", "sounds")
RATE = 44100
ATTACK = 0.014  # slow enough to have no "click" at the start of a note
RELEASE = 0.08  # final fade so a note never ends abruptly
# (frequency ratio, level, how much faster than the fundamental it fades)
PARTIALS = ((1.0, 1.0, 1.0), (2.0, 0.10, 2.0), (3.0, 0.03, 3.5))
ECHOES = ((0.085, 0.16), (0.170, 0.06))  # (delay in seconds, level)

A4, C5, D5, E5, F5, G5, B5, C6 = 440.0, 523.25, 587.33, 659.26, 698.46, 783.99, 987.77, 1046.5

# name -> (peak in dBFS, list of (start in seconds, frequency, length in seconds))
PHRASE = [(0.0, F5, 0.34), (0.13, D5, 0.34), (0.26, A4, 0.42)]
SECOND = 0.62  # start of the repetition
SOUNDS = {
    "low": (-15.0, [(0.0, E5, 0.40), (0.13, B5, 0.55)]),
    "critical": (-12.5, PHRASE + [(SECOND + start, freq, length) for start, freq, length in PHRASE]),
    "charged": (-15.5, [(0.0, C5, 0.32), (0.08, E5, 0.32), (0.16, G5, 0.36), (0.24, C6, 0.55)]),
}


def tone(freq, length):
    count = int(RATE * length)
    out = []
    for i in range(count):
        t = i / RATE
        attack = 0.5 - 0.5 * math.cos(math.pi * min(1.0, t / ATTACK))
        release = 0.5 - 0.5 * math.cos(math.pi * min(1.0, (count - 1 - i) / (RATE * RELEASE)))
        body = sum(level * math.exp(-4.5 * fade * t / length) * math.sin(2 * math.pi * freq * ratio * t)
                   for ratio, level, fade in PARTIALS)
        out.append(attack * release * body)
    return out


def render(peak_db, notes):
    tail = max(delay for delay, _level in ECHOES)
    dry = [0.0] * int(RATE * (max(start + length for start, _f, length in notes) + tail))
    for start, freq, length in notes:
        first = int(RATE * start)
        for i, v in enumerate(tone(freq, length)):
            dry[first + i] += v
    out = list(dry)
    for delay, level in ECHOES:
        shift = int(RATE * delay)
        for i in range(shift, len(out)):
            out[i] += level * dry[i - shift]
    scale = 10 ** (peak_db / 20) / max(map(abs, out))
    return [round(v * scale * 32767) for v in out]


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (peak_db, notes) in SOUNDS.items():
        samples = render(peak_db, notes)
        path = os.path.join(OUT, f"{name}.wav")
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        print(f"{path}  {len(samples) / RATE:.2f} s")


if __name__ == "__main__":
    main()
