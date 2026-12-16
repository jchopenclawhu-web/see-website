#!/usr/bin/env python3
"""Within-voice check: does each letter-sound clip match the same sound in Uncle John's
own keyword words?

Every word clip on the board came from the known-correct pass, so the sound at the start
(or end) of that word is a known example of that sound in the SAME voice. Comparing our
letter model against it avoids the trap of cross-voice distance, which is dominated by
voice mismatch rather than by the sound -- against a foreign voice, even OpenLetterSounds'
own human-reviewed clips look like 21/26 mismatches.

For each letter we take the keyword word's onset (or its coda for the continuants that
SEE teaches at the end of a word) and ask the phoneme recogniser what it hears there and
in our model.

Usage: check_against_words.py
"""
import importlib.util
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cp', os.path.join(HERE, 'check_phonemes.py'))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

SOUNDS = '/home/coder/see-website/audio/phonics/sounds'
WORDS = '/home/coder/see-website/audio/phonics/words'
SR = 16000

# letter -> (keyword word file, where the sound sits in that word, expected IPA)
# SEE's position rule: voiced stops b d g stay at the onset; the rest are taught as a
# word-final sound (f v s z m n l r sh ch th ng x ck).
ONSET = {'b': ('bat', 'b'), 'c': ('cat', 'k'), 'd': ('dog', 'd'), 'g': ('go', 'ɡ'),
         'j': ('jet', 'dʒ'), 'k': ('kid', 'k'), 'p': ('pig', 'p'), 'q': ('queen', 'kw'),
         't': ('top', 't'), 'w': ('web', 'w'), 'y': ('yes', 'j')}
CODA = {'f': ('off', 'f'), 'l': ('ball', 'l'), 'm': ('ram', 'm'), 'n': ('sun', 'n'),
        'r': ('car', 'ɹ'), 's': ('bus', 's'), 'v': ('save', 'v'), 'x': ('box', 'ks'),
        'sh': ('wish', 'ʃ'), 'ch': ('much', 'tʃ'), 'th': ('bath', 'θ'), 'ng': ('king', 'ŋ')}


def clip_at(path, start, dur):
    a = cp.load_audio(path)
    s = int(start * SR)
    e = s + int(dur * SR)
    return a[s:e] if e <= len(a) else a[s:]


def heard_of(sig):
    if len(sig) < int(0.02 * SR):
        return '(silence)'
    return ' '.join(cp.heard(cp.posteriors(sig))) or '(silence)'


def main():
    print(f"{'L':3s} {'our model':16s} {'keyword':9s} {'in the word':16s} {'verdict'}")
    print('-' * 68)
    for table, where in ((ONSET, 'onset'), (CODA, 'coda')):
        for L, (word, ipa) in table.items():
            sp = os.path.join(SOUNDS, f'{L}.mp3')
            wp = os.path.join(WORDS, f'{word}.mp3')
            if not os.path.exists(sp) or not os.path.exists(wp):
                print(f'{L:3s} (missing {word})')
                continue
            our = heard_of(cp.load_audio(sp))
            w = cp.load_audio(wp)
            # onset = first 150 ms; coda = last 220 ms
            if where == 'onset':
                seg = w[:int(0.15 * SR)]
            else:
                seg = w[-int(0.22 * SR):]
            inword = heard_of(seg)
            flat_o = our.replace(' ', '')
            flat_w = inword.replace(' ', '')
            agree = (ipa in flat_o) and (ipa in flat_w)
            if ipa in flat_o and ipa not in flat_w:
                verdict = 'model has it, word unclear'
            elif ipa in flat_o:
                verdict = 'AGREE'
            elif ipa in flat_w:
                verdict = 'model unclear, word has it'
            else:
                verdict = 'DISAGREE'
            print(f"{L:3s} {our:16s} {word:9s} {inword:16s} {verdict}", flush=True)


if __name__ == '__main__':
    main()
