#!/usr/bin/env python3
"""Score each of SEE's letter-sound clips against the OpenLetterSounds reference set.

For every clip on the board, compute the DTW phoneme distance to all 26 reference
clips and report the closest match. A clip whose nearest reference is NOT its own
letter is mislabelled -- which is exactly the bug that shipped in December, when b.mp3
held the number "one" and c.mp3 held the /b/ sound.

The distance is the one OpenLetterSounds uses: DTW over speech frames with a
-log(p.q) cost, on the posteriors of the wav2vec2 IPA recogniser.

Usage: score_against_refs.py [--refs DIR] [--sounds DIR]
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('cp', os.path.join(HERE, 'check_phonemes.py'))
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

LETTERS = list('abcdefghijklmnopqrstuvwxyz')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--refs', default='/tmp/ols_dl')
    ap.add_argument('--sounds', default='/home/coder/see-website/audio/phonics/sounds')
    ap.add_argument('--verbose', action='store_true')
    args = ap.parse_args()

    refs = {}
    for L in LETTERS:
        p = os.path.join(args.refs, f'{L}.wav')
        if os.path.exists(p):
            refs[L] = cp.posteriors(cp.load_audio(p))
    print(f'reference set: {len(refs)} letters', flush=True)

    rows = []
    for L in LETTERS:
        p = os.path.join(args.sounds, f'{L}.mp3')
        if not os.path.exists(p):
            continue
        post = cp.posteriors(cp.load_audio(p))
        heard = ' '.join(cp.heard(post)) or '(silence)'
        dists = {k: cp.distance(post, v) for k, v in refs.items()}
        best = sorted(dists.items(), key=lambda kv: kv[1])
        top, d_top = best[0]
        own = dists.get(L, float('inf'))
        rank = [k for k, _ in best].index(L) + 1 if L in dists else -1
        ok = 'OK ' if top == L else 'MISMATCH'
        rows.append({'letter': L, 'heard': heard, 'nearest': top,
                     'nearest_distance': round(d_top, 4),
                     'own_distance': round(own, 4), 'own_rank': rank,
                     'verdict': ok})
        print(f"{L:2s} {ok:9s} nearest={top} ({d_top:.3f})   "
              f"own({L})={own:.3f} rank#{rank}   heard: {heard}", flush=True)
        if args.verbose:
            print('      ', '  '.join(f'{k}:{v:.2f}' for k, v in best[:5]))

    mism = [r for r in rows if r['verdict'] != 'OK ']
    print(f'\nchecked {len(rows)} clips; mismatches: {len(mism)}')
    for r in mism:
        print(f"  {r['letter']}: nearest is {r['nearest']} ({r['nearest_distance']}) "
              f"own {r['own_distance']} rank {r['own_rank']} heard {r['heard']!r}")
    json.dump(rows, open('/home/coder/.hermes/cache/scratch/phoneme_scores.json', 'w'), indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
