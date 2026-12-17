#!/usr/bin/env python3
"""Generate the minibook SENTENCE audio with edge-tts.

The minibooks are the Pre-K classroom material (`0 Minibooks for Phonics.pdf`).
Each book is a fixed sentence frame with one slot; the game plays the
sentence and the child taps the word that fills the slot. That needs one
sentence clip per target word — 142 clips for 21 books.

Some of those words already exist as Uncle John's board word clips, but
those are single words read in isolation; the sentence is new material, so
it is synthesised here.

Voice: en-US-AriaNeural. It was chosen by measuring, not by ear — the 28
taught-book words were synthesised with five candidate voices and read back
with the wav2vec2 IPA recogniser; Aria was the only voice that read all 28
correctly (en-US-GuyNeural turned "bat" into "v ɛ t" and en-US-AndrewNeural
turned it into "b aː d").

This is NOT Uncle John's voice. The site credits him for the phoneme board;
the minibook mode is labelled as a different voice so nothing pretends
otherwise. Re-recording later is a drop-in: same paths, same filenames.

Usage:
    python3 scripts/build_minibook_audio.py [--books B,C,D,F] [--force]
"""
import argparse
import asyncio
import json
import os
import re
import sys

ROOT = '/home/coder/see-website'
VOICE = 'en-US-AriaNeural'   # measured best for these words
DEFAULT_RATE = '-30%'        # deliberately slow: these are read TO a four-year-old

DATA = os.path.join(ROOT, 'data', 'minibooks.json')
AUDIO = os.path.join(ROOT, 'audio', 'minibooks')


def slug(word):
    """Safe filename for a word: 'x-ray' -> 'x-ray', 'Zack' -> 'zack'."""
    s = word.lower()
    s = re.sub(r"[^a-z0-9]+", '-', s).strip('-')
    return s or 'word'


async def speak(text, path, rate):
    import edge_tts
    os.makedirs(os.path.dirname(path), exist_ok=True)
    await edge_tts.Communicate(text, VOICE, rate=rate).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--books', default='', help='comma list of books (default: all)')
    ap.add_argument('--force', action='store_true', help='re-render existing files')
    ap.add_argument('--rate', default=DEFAULT_RATE,
                    help='TTS speed, e.g. -30%% (default %s); -10%% is normal pace' % DEFAULT_RATE)
    args = ap.parse_args()

    data = json.load(open(DATA, encoding='utf-8'))
    books = data['books']
    if args.books:
        want = [b.strip().upper() for b in args.books.split(',') if b.strip()]
        books = [b for b in books if b['letter'] in want]

    todo = []
    for b in books:
        for w in b['words']:
            path = os.path.join(AUDIO, b['letter'], slug(w['word']) + '.mp3')
            if args.force or not (os.path.exists(path) and os.path.getsize(path) > 1000):
                todo.append((w['sentence'], path))

    print('sentences: %d to render, %d already exist'
          % (len(todo), sum(len(b['words']) for b in books) - len(todo)))
    print('rate: %s' % args.rate)

    async def run():
        for text, path in todo:
            await speak(text, path, args.rate)
    if todo:
        asyncio.run(run())
    print('done -> %s' % AUDIO)


if __name__ == '__main__':
    main()
