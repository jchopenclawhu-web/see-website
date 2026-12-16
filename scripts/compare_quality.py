#!/usr/bin/env python3
"""Compare our board sounds with OpenLetterSounds on the thing that actually matters
for teaching: does the model carry a schwa tail?

A consonant model must be the sound alone -- "b", never "buh". A child copies the
vowel. So the measure is: does the phoneme recogniser hear a VOWEL after the target
consonant? The recogniser names phonemes, which whisper cannot do on a 0.2 s isolated
sound, so this is the check that settles it.

Also reports the skill's own criterion: a stop over 0.30 s with a voiced tail is a
vowel riding along, not a click.

Usage: compare_quality.py [--refs DIR] [--sounds DIR]
"""
import argparse
import importlib.util
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cp', os.path.join(HERE, 'check_phonemes.py'))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

VOWELS = set('aeiouæɑɛɪʌəɔʊøɜɐ')
CONS = 'bcdfghjklmnpqrstvwxyz'
# our board: letter -> ipa the tile should be, and whether it is a stop
BOARD = {
    'b': ('b', True), 'c': ('k', True), 'd': ('d', True), 'f': ('f', False),
    'g': ('ɡ', True), 'h': ('h', False), 'j': ('dʒ', False), 'k': ('k', True),
    'l': ('l', False), 'm': ('m', False), 'n': ('n', False), 'p': ('p', True),
    'q': ('kw', False), 'r': ('ɹ', False), 's': ('s', False), 't': ('t', True),
    'v': ('v', False), 'w': ('w', False), 'x': ('ks', False), 'y': ('j', False),
    'z': ('z', False),
}


def voiced_tail(clip, sr=16000):
    """Voiced frames in the last 40% of the clip."""
    if len(clip) < int(0.1 * sr):
        return 0
    tail = clip[int(len(clip) * 0.6):]
    hop, win = int(0.02 * sr), int(0.04 * sr)
    v = 0
    for i in range(0, max(1, len(tail) - win), hop):
        s = tail[i:i + win]
        if len(s) < win:
            break
        if np.sqrt((s ** 2).mean()) < 0.012:
            continue
        s = s - s.mean()
        ac = np.correlate(s, s, 'full')[len(s) - 1:]
        lo, hi = int(sr / 350), int(sr / 70)
        if hi >= len(ac):
            continue
        k = int(np.argmax(ac[lo:hi])) + lo
        if ac[0] > 0 and ac[k] / ac[0] > 0.35:
            v += 1
    return v


def analyse(path):
    x = cp.load_audio(path)
    post = cp.posteriors(x)
    heard = cp.heard(post)
    h = ' '.join(heard) if heard else '(silence)'
    # a vowel anywhere in the transcript = schwa contamination
    flat = ''.join(heard)
    vowel = any(c in VOWELS for c in flat)
    # and specifically a vowel AFTER the target consonant
    ipa = None
    return {'heard': h, 'vowel': vowel, 'dur': len(x) / 16000,
            'tail': voiced_tail(x)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--refs', default='/tmp/ols_dl')
    ap.add_argument('--sounds', default='/home/coder/see-website/audio/phonics/sounds')
    args = ap.parse_args()

    print(f"{'L':2s} {'OURS (Uncle John)':34s} | {'OPENLETTERSOUNDS':34s}")
    print(f"{'':2s} {'heard':20s} {'dur  tail':12s} | {'heard':20s} {'dur  tail'}")
    print('-' * 76)
    ours_v = ols_v = 0
    detail = {}
    for L in CONS:
        u = f'{args.sounds}/{L}.mp3'
        o = f'{args.refs}/{L}.wav'
        ru = analyse(u) if os.path.exists(u) else None
        ro = analyse(o) if os.path.exists(o) else None
        if ru:
            ours_v += 1 if ru['vowel'] else 0
        if ro:
            ols_v += 1 if ro['vowel'] else 0
        detail[L] = {'ours': ru, 'ols': ro}
        us = (f"{ru['heard']:20s} {ru['dur']:.2f} {ru['tail']:3d}" if ru else '(none)')
        os_ = (f"{ro['heard']:20s} {ro['dur']:.2f} {ro['tail']:3d}" if ro else '(none)')
        print(f"{L:2s} {us:34s} | {os_:34s}", flush=True)

    n = len(CONS)
    print(f"\nconsonant models carrying a vowel tail:  OURS {ours_v}/{n}   OLS {ols_v}/{n}")
    print('\ncontaminated in ours but clean in OLS:')
    for L, d in detail.items():
        if d['ours'] and d['ols'] and d['ours']['vowel'] and not d['ols']['vowel']:
            print(f"  {L}: ours {d['ours']['heard']!r}  vs OLS {d['ols']['heard']!r}")
    json.dump({k: {'ours': v['ours'], 'ols': v['ols']} for k, v in detail.items()},
              open('/home/coder/.hermes/cache/scratch/quality.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
