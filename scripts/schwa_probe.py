#!/usr/bin/env python3
"""Can the schwa tail be trimmed off our own clips, or do the letters need re-recording?

The advice from other AIs is that stop consonants (b d g p t k) "physically cannot be
voiced alone, so a tiny 'buh' is unavoidable -- every phonics program clips it as short
as possible". That is a claim about PHYSICS, so test it against evidence: the
OpenLetterSounds clips are CC0, human-reviewed, and were produced by the same kind of
recording process. If OLS's b/d/g carry a schwa and its c/k/p/t do not, the constraint is
real for the voiced stops and not for the voiceless ones, and the fix differs by letter.

Then test our own clips: trim them progressively and see whether a clean phoneme appears
at the front, which would mean we can fix them by trimming rather than re-recording.

Usage: schwa_probe.py
"""
import importlib.util
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cp', os.path.join(HERE, 'check_phonemes.py'))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

SR = 16000
OURS = '/home/coder/see-website/audio/phonics/sounds'
OLS = '/home/coder/see-phonics-models/refs/openlettersounds'

VOICED_STOPS = 'bdg'
VOICELESS_STOPS = 'ckpt'


def heard(sig):
    if len(sig) < int(0.02 * SR):
        return '(silence)'
    return ' '.join(cp.heard(cp.posteriors(sig))) or '(silence)'


def tail_energy(sig):
    """RMS of the last 30% vs the first 40%: a schwa tail makes the end much louder."""
    if len(sig) < int(0.08 * SR):
        return 0.0
    head = sig[:int(len(sig) * 0.4)]
    tail = sig[int(len(sig) * 0.7):]
    if not len(head) or not len(tail):
        return 0.0
    return float(np.sqrt((tail ** 2).mean()) / (np.sqrt((head ** 2).mean()) + 1e-9))


def main():
    print('Does a schwa tail appear on the STOP consonants? (voice of the SAME kind of '
          'recorder for each column)\n')
    print(f"{'L':3s} {'OUR clip':14s} {'tail/head':10s} | {'OLS clip':14s} {'tail/head'}")
    print('-' * 68)
    for group, letters in (('voiced stops', VOICED_STOPS), ('voiceless stops', VOICELESS_STOPS)):
        print(f'-- {group}')
        for L in letters:
            op = os.path.join(OURS, f'{L}.mp3')
            rp = os.path.join(OLS, f'{L}.wav')
            oh = th = rh = ''
            if os.path.exists(op):
                a = cp.load_audio(op)
                oh = heard(a)
                th = tail_energy(a)
            if os.path.exists(rp):
                b = cp.load_audio(rp)
                rh = heard(b)
            print(f'{L:3s} {oh:14s} {th:10.2f} | {rh:14s}')

    print('\n\nCan we trim the schwa off our own clips? (each row = a different trim point)')
    for L in 'bcdgktp':
        op = os.path.join(OURS, f'{L}.mp3')
        if not os.path.exists(op):
            continue
        a = cp.load_audio(op)
        print(f'-- {L}  full: {heard(a)!r}')
        for cut in (0.10, 0.14, 0.18, 0.22):
            seg = a[:int(cut * SR)]
            if len(seg) < int(0.02 * SR):
                continue
            print(f'     trim to {cut:.2f}s -> {heard(seg)!r}', flush=True)


if __name__ == '__main__':
    main()
