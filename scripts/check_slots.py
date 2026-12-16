#!/usr/bin/env python3
"""What does the phoneme recogniser hear in each montage slot?

For all 40 numbered slots: cut the clip out of the gap between announcement N and
announcement N+1, then run the wav2vec2 IPA recogniser over it. The transcript is
compared with the letter that slot should hold (slot N -> ORDER[(N-1)//2]).

The recogniser names phonemes, which whisper cannot do on a 0.2 s isolated sound, so
this is the check that actually settles whether a letter tile holds the right sound.

Usage: check_slots.py [--refs DIR]
"""
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cp', os.path.join(HERE, 'check_phonemes.py'))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

ORDER = ['b', 'c', 'd', 'f', 'g', 'h', 'j', 'k', 'l', 'm',
         'n', 'p', 'q', 'r', 's', 't', 'v', 'w', 'y', 'z']
# what the recogniser should hear for each letter (IPA), using this curriculum
#   c is /k/, q is /kw/, x is /ks/, y is /j/
EXPECT = {
    'b': 'b', 'c': 'k', 'd': 'd', 'f': 'f', 'g': 'ɡ', 'h': 'h', 'j': 'dʒ',
    'k': 'k', 'l': 'l', 'm': 'm', 'n': 'n', 'p': 'p', 'q': 'kw', 'r': 'ɹ',
    's': 's', 't': 't', 'v': 'v', 'w': 'w', 'y': 'j', 'z': 'z',
}
MODELS = '/home/coder/see-phonics-models'
SRC = os.path.join(MODELS, 's2_numbered_fixed.ogg')
SR = 16000


def load():
    import subprocess
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-ar', str(SR), '-ac', '1',
                    '-f', 'f32le', '-'], check=True, stdout=open('/tmp/_slot.pcm', 'wb'))
    with open('/tmp/_slot.pcm', 'rb') as f:
        return np.frombuffer(f.read(), dtype=np.float32)


def envelope(a, hop=0.01, win=0.04):
    h, wd = int(hop * SR), int(win * SR)
    n = max(1, (len(a) - wd) // h + 1)
    return np.array([np.sqrt((a[i * h:i * h + wd] ** 2).mean()) for i in range(n)])


def last_region(a, lo, hi, rel=0.06):
    seg = a[int(lo * SR):int(hi * SR)]
    rms = envelope(seg)
    if len(rms) == 0:
        return None
    peak = float(rms.max())
    if peak <= 0:
        return None
    on = rms > peak * rel
    idx = np.where(on)[0]
    if len(idx) == 0:
        return None
    end = idx[-1]
    start = end
    while start - 1 >= 0 and on[start - 1]:
        start -= 1
    lo2 = peak * rel * 0.25
    while start - 1 >= 0 and rms[start - 1] > lo2:
        start -= 1
    while end + 1 < len(on) and rms[end + 1] > lo2:
        end += 1
    return lo + start * 0.01, lo + (end + 1) * 0.01 + 0.04


def main():
    d = load()
    labels = json.load(open(os.path.join(MODELS, 'group_labels.json')))
    anns = {}
    for i, g in enumerate(labels):
        if g['num'] is not None:
            anns.setdefault(g['num'], []).append(i)
    seq = []
    for n in range(1, 41):
        if n in anns:
            for i in anns[n]:
                seq.append((n, i))
    seq.sort(key=lambda x: labels[x[1]]['a'])

    print(f"{'slot':4s} {'want':5s} {'heard':16s} {'verdict':10s} {'span':16s}")
    print('-' * 60)
    bad = []
    for k, (n, gi) in enumerate(seq):
        letter = ORDER[k // 2] if k // 2 < len(ORDER) else '?'
        a1 = labels[gi]['b'] - 0.02
        hi = labels[seq[k + 1][1]]['a'] - 0.02 if k + 1 < len(seq) else len(d) / SR
        reg = last_region(d, a1, max(hi, a1 + 0.05))
        if reg is None:
            print(f'{k+1:<4d} {letter:5s} (no region)')
            continue
        aa, bb = reg
        clip = d[int(aa * SR):int(bb * SR)]
        post = cp.posteriors(clip)
        heard = ' '.join(cp.heard(post)) or '(silence)'
        want = EXPECT.get(letter, '')
        # a vowel in the transcript means the model carries a schwa tail
        has_vowel = any(c in 'aeiouæɑɛɪʌəɔʊøɜɐ' for c in heard.replace(' ', ''))
        want_ok = want and want.split()[0] in heard.replace(' ', '')
        verdict = 'OK' if (want_ok and not has_vowel) else ('schwa' if want_ok else 'WRONG')
        if verdict != 'OK':
            bad.append((k + 1, letter, heard, verdict))
        print(f'{k+1:<4d} {letter:5s} {heard:16s} {verdict:10s} {aa:6.2f}-{bb:6.2f}', flush=True)
    print(f'\nslots not clean: {len(bad)}/40')
    for s, L, h, v in bad:
        print(f'  slot {s} {L}: {h!r} ({v})')


if __name__ == '__main__':
    main()
