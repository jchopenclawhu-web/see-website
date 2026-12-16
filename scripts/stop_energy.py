#!/usr/bin/env python3
"""Energy profile of each stop consonant: is the release audible at all?

A voiceless stop that is too quiet or too short is not "a tiny buh", it is an inaudible
clip -- the child hears nothing and the tile looks broken. This measures the burst: peak
level, duration, and the onset centroid that says where the release is.

Usage: stop_energy.py
"""
import os
import subprocess

import numpy as np

SR = 16000
S = '/home/coder/see-website/audio/phonics/sounds'
O = '/home/coder/see-phonics-models/refs/openlettersounds'


def load(path):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ar', str(SR), '-ac', '1',
                    '-f', 's16le', '/tmp/_e.pcm'], check=True)
    return np.frombuffer(open('/tmp/_e.pcm', 'rb').read(), dtype=np.int16).astype(float)


def profile(a):
    dur = len(a) / SR
    rms = float(np.sqrt((a ** 2).mean()))
    peak = float(np.abs(a).max())
    x = a[:int(0.025 * SR)]
    cen = 0.0
    if len(x) > 16:
        S_ = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        fr = np.fft.rfftfreq(len(x), 1.0 / SR)
        tot = S_.sum()
        if tot > 0:
            cen = float((S_ * fr).sum() / tot)
    # where is the peak? (the release should be near the start)
    idx = int(np.argmax(np.abs(a))) / SR
    return dur, rms, peak, cen, idx


print(f"{'L':3s} | {'OURS  dur   rms  peak  cent  peak@':34s} | {'OLS  dur   rms  peak  cent'}")
print('-' * 96)
for L in 'bdgckptfsz':
    row = f'{L:3s} |'
    for p in (f'{S}/{L}.mp3', f'{O}/{L}.wav'):
        if not os.path.exists(p):
            row += f" {'(none)':34s}|"
            continue
        d, r, pk, c, ip = profile(load(p))
        row += f' {d:5.2f} {r:5.0f} {pk:5.0f} {c:4.0f} {ip:4.2f}      |'
    print(row, flush=True)
