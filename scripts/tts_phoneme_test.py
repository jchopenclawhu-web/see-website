#!/usr/bin/env python3
"""Test SSML <phoneme> tags through edge-tts (Azure voices, no key needed for edge-tts).

Two things to find out:
  1. Can a bare phoneme be spoken at all? Azure wants a grapheme base with a phoneme
     alternative; a letter name is not a sound.
  2. Does the phoneme tag actually change the pronunciation, and does it work for
     blending/sound-out style demos ("sss", "mmm") rather than only whole words?

Usage: tts_phoneme_test.py [--out DIR]
"""
import argparse
import asyncio
import os
import subprocess
import sys

import edge_tts

VOICE = 'en-US-GuyNeural'          # male, US
VOICE_F = 'en-US-JennyNeural'      # female, US

# (label, ssml text) -- phoneme base is a spelling Azure accepts, alt is IPA
CASES = [
    ('word_plain', '<speak>bat</speak>'),
    ('word_phoneme', '<speak><phoneme alphabet="ipa" ph="bæt">bat</phoneme></speak>'),
    ('word_k_sound', '<speak><phoneme alphabet="ipa" ph="ˈkæt">cat</phoneme></speak>'),
    ('word_g_sound', '<speak><phoneme alphabet="ipa" ph="ˈɡoʊ">go</phoneme></speak>'),
    ('letter_b_name', '<speak>B</speak>'),
    ('sound_b_short', '<speak><phoneme alphabet="ipa" ph="b">b</phoneme></speak>'),
    ('sound_b_uh', '<speak><phoneme alphabet="ipa" ph="bə">buh</phoneme></speak>'),
    ('sound_p', '<speak><phoneme alphabet="ipa" ph="p">p</phoneme></speak>'),
    ('sound_sss', '<speak><phoneme alphabet="ipa" ph="s">sss</phoneme></speak>'),
    ('sound_mmm', '<speak><phoneme alphabet="ipa" ph="m">mmm</phoneme></speak>'),
    ('blend_sat', '<speak><phoneme alphabet="ipa" ph="sæt">sat</phoneme></speak>'),
]


async def render(text, voice, path):
    comm = edge_tts.Communicate(text, voice)
    await comm.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/tmp/tts_test')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    print(f'voice: {VOICE} (edge-tts {edge_tts.__version__})\n')
    for label, ssml in CASES:
        path = os.path.join(args.out, f'{label}.mp3')
        try:
            asyncio.run(render(ssml, VOICE, path))
        except Exception as e:
            print(f'{label:16s} FAILED: {type(e).__name__}: {e}')
            continue
        size = os.path.getsize(path) if os.path.exists(path) else 0
        dur = 0.0
        if size:
            out = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                 '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip()
            dur = float(out) if out else 0.0
        print(f'{label:16s} ok  {size:6d} bytes  {dur:5.2f}s   {ssml}', flush=True)


if __name__ == '__main__':
    main()
