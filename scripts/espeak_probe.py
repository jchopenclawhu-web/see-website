#!/usr/bin/env python3
"""Can espeak-ng produce a bare phoneme from IPA, and does it pass the recogniser?

OpenLetterSounds covers only the 26 letters. Our board has 46 tiles: the 8 digraphs
(sh ch th th ng ck qu wh) and the 12 long-vowel teams (a_e ee i_e o_e u_e oo ar or er
oy ou aw) are in nobody's free set. espeak-ng takes IPA directly, so it can synthesise
any of them offline -- the question is whether the result is usable.

For each sound: synthesise from IPA alone, and from a spelling that carries the same
phoneme, then ask the phoneme recogniser what it hears and measure the schwa tail.

Usage: espeak_probe.py
"""
import importlib.util
import os
import subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cp', os.path.join(HERE, 'check_phonemes.py'))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

SR = 16000
V = 'en-us'
OUT = '/tmp/espeak'

# the 20 tiles OpenLetterSounds does not cover
TILES = [
    ('sh', 'ʃ', 'sh'), ('ch', 'tʃ', 'ch'), ('th_final', 'θ', 'th'), ('th_voiced', 'ð', 'th'),
    ('ng', 'ŋ', 'ng'), ('ck', 'k', 'ck'), ('qu', 'kw', 'qu'), ('wh', 'w', 'wh'),
    ('a_e', 'eɪ', 'cake'), ('ee', 'iː', 'tree'), ('i_e', 'aɪ', 'bike'),
    ('o_e', 'oʊ', 'bone'), ('u_e', 'juː', 'cube'), ('oo', 'uː', 'moon'),
    ('ar', 'ɑr', 'car'), ('or', 'ɔr', 'for'), ('er', 'ɜr', 'her'),
    ('oy', 'ɔɪ', 'boy'), ('ou', 'aʊ', 'out'), ('aw', 'ɔː', 'saw'),
]


def synth(ipa, path):
    """espeak-ng reads IPA between [[ ]] when given --ipa style phoneme input."""
    r = subprocess.run(['espeak-ng', '-v', V, '-s', '150', '--stdin', '-w', path],
                       input=f'[[{ipa}]]', text=True, capture_output=True)
    return r.returncode == 0 and os.path.exists(path) and os.path.getsize(path) > 1000


def heard_of(path):
    a = cp.load_audio(path)
    h = ' '.join(cp.heard(cp.posteriors(a))) or '(silence)'
    return h, len(a) / SR


def main():
    os.makedirs(OUT, exist_ok=True)
    print(f"{'tile':11s} {'ipa':6s} {'heard':14s} {'dur':6s}  status")
    print('-' * 58)
    ok = 0
    for name, ipa, spelling in TILES:
        p = os.path.join(OUT, f'{name}.wav')
        if not synth(ipa, p):
            print(f'{name:11s} {ipa:6s} {"-":14s} {"-":6s}  SYNTH FAILED')
            continue
        h, d = heard_of(p)
        match = ipa.replace('ː', '').replace('ː', '') in h.replace(' ', '')
        status = 'ok' if match else 'heard differently'
        ok += 1 if match else 0
        print(f'{name:11s} {ipa:6s} {h:14s} {d:5.2f}s  {status}', flush=True)
    print(f'\nrecogniser confirmed {ok}/{len(TILES)} tiles from IPA alone')


if __name__ == '__main__':
    main()
