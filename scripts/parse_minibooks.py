#!/usr/bin/env python3
"""Parse `0 Minibooks for Phonics.pdf` into data/minibooks.json.

The minibooks are the Pre-K classroom material: 21 consonant books (B-Z
minus the vowels E, I, O, U), each one a fixed sentence frame with a
single slot, and seven target words that all carry the book's letter sound:

    Mini Book B
    This is a bat.  This is a boy.  This is a bug.  ...

The PDF is the authority for the sentences, so the target words are listed
explicitly here and each is matched back to its own sentence in the PDF
text. Listing the words instead of guessing them from the frame is what
makes the "same initial sound" distractors safe: every book really does
hold seven words that start with its letter.

The sound chant is stripped first, then the word-level print errors are
fixed (skill see-phonics-curriculum, "Known errors to fix before filming"):
  * Book V   "vocano"        -> volcano
  * Book Q   "This a duck."  -> "This is a duck."
Book S prints "s s s skey" for sky; that is the chant itself, so it
disappears with the chant and never reaches the sentence.

Usage:
    python3 scripts/parse_minibooks.py <path-to-pdf> [--out data/minibooks.json]
"""
import argparse
import json
import os
import re
import subprocess
import sys

# letter -> the seven target words, in book order
BOOKS = {
    'B': ['bat', 'boy', 'bug', 'bed', 'bike', 'ball', 'baby'],
    'C': ['cat', 'cup', 'cow', 'car', 'can', 'cap', 'cake'],
    'D': ['dog', 'doll', 'duck', 'deer', 'dress', 'door', 'drum'],
    'F': ['frog', 'farm', 'fan', 'fox', 'fish', 'foot', 'fly'],
    'G': ['glue', 'girl', 'goat', 'grass', 'gift', 'goose', 'garden'],
    'H': ['hat', 'ham', 'hill', 'hand', 'house', 'heart', 'hotdog'],
    'J': ['jet', 'jar', 'jelly', 'jeep', 'jacket', 'jump', 'jog'],
    'K': ['kid', 'key', 'king', 'kite', 'kitten', 'kangaroo', 'koala'],
    'L': ['log', 'leaf', 'lamp', 'lamb', 'lion', 'lock', 'lizard'],
    'M': ['mom', 'map', 'mug', 'milk', 'mat', 'mess', 'mop'],
    'N': ['net', 'nut', 'note', 'nose', 'nest', 'nine', 'nail'],
    'P': ['pet', 'pot', 'pan', 'pen', 'pig', 'park', 'pool'],
    'Q': ['queen', 'quiet', 'quick', 'duck', 'quack'],
    'R': ['rat', 'ring', 'robot', 'rose', 'rock', 'rain', 'rabbit'],
    'S': ['sky', 'star', 'snow', 'sled', 'sand', 'snake', 'snail'],
    'T': ['toy', 'tent', 'tree', 'tub', 'turtle', 'train', 'truck'],
    'V': ['van', 'vet', 'vase', 'vine', 'volcano', 'violin', 'vacuum'],
    'W': ['web', 'wasp', 'wall', 'well', 'water', 'wand', 'wagon'],
    'X': ['box', 'fox', 'ax', 'ox', 'six', 'exit', 'x-ray'],
    'Y': ['yo-yo', 'yard', 'yarn', 'yak', 'yolk', 'yellow', 'yogurt'],
    'Z': ['Zack', 'zebra', 'zoo', 'zipper'],
}

# print errors in the source PDF, fixed before anything is read aloud
FIXES = [
    ('vocano', 'volcano'),
    ('This a duck.', 'This is a duck.'),
]

# books the class has worked through (Chun, 2026-12) -> taught in class
TAUGHT = ['B', 'C', 'D', 'F']

# Book Q is a rhyme book and its lines do not map one-to-one onto words,
# so each target word is pinned to its own line by hand.
Q_SENTENCES = {
    'queen': 'This is a queen.',
    'quiet': 'Be quiet, Queen!',
    'quick': 'The queen is quick.',
    'duck': 'This is a duck.',
    'quack': 'Quack! Quack!',
}


def pdf_text(path):
    out = subprocess.run(['pdftotext', '-layout', path, '-'],
                         check=True, capture_output=True, text=True)
    return out.stdout


def strip_chant(line):
    """Drop the trailing sound chant.

    'Do you like the rat? r r r rat'  -> 'Do you like the rat?'
    'This is a queen. qu qu qu queen'   -> 'This is a queen.'
    'I see the sky. s s s skey'        -> 'I see the sky.'
    """
    line = re.sub(r'\s+\b([a-z]{1,2})\s+\1\s+\1\s+[^.]*$', '', line, flags=re.I)
    return line.strip()


def clean(line):
    for a, b in FIXES:
        line = line.replace(a, b)
    return line.strip()


def parse_sections(text):
    """{letter: [sentence, ...]} in book order, chant already removed."""
    books, cur = {}, None
    for raw in text.splitlines():
        line = clean(raw)
        m = re.match(r'^Mini Book ([A-Z])\s*$', line)
        if m:
            cur = m.group(1)
            books[cur] = []
            continue
        if cur is None or not line:
            continue
        sent = strip_chant(line)
        if sent:
            books[cur].append(sent)
    return books


def sentence_for(letter, lines, word):
    """The sentence in this book that carries `word`."""
    if letter == 'Q':
        return Q_SENTENCES.get(word)
    target = word.lower()
    for sent in lines:
        # match the word as a whole token, allowing 'x-ray' / 'yo-yo'
        if re.search(r'\b' + re.escape(target) + r'\b', sent.lower()):
            return sent
    return None


def frame_of(sentence, word):
    """The sentence with the target word blanked out -> the reading frame."""
    m = re.search(r'\b' + re.escape(word) + r'\b', sentence, re.I)
    if not m:
        return None
    return (sentence[:m.start()] + '____' + sentence[m.end():]).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf')
    ap.add_argument('--out', default=None)
    args = ap.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = args.out or os.path.join(root, 'data', 'minibooks.json')

    sections = parse_sections(pdf_text(args.pdf))

    books, missing = [], []
    for letter, words in BOOKS.items():
        lines = sections.get(letter)
        if not lines:
            missing.append('%s (no section in PDF)' % letter)
            continue
        items, bad = [], []
        for w in words:
            sent = sentence_for(letter, lines, w)
            frame = frame_of(sent, w) if sent else None
            if not sent or frame is None:
                bad.append(w)
                continue
            if not sent.endswith(('.', '!', '?')):
                sent += '.'
            items.append({'word': w, 'sentence': sent, 'frame': frame})
        if bad:
            missing.append('%s (no sentence for: %s)' % (letter, ', '.join(bad)))
        books.append({
            'letter': letter,
            'taught': letter in TAUGHT,
            'words': items,
        })

    data = {'books': books, 'taught': TAUGHT}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    total = sum(len(b['words']) for b in books)
    print('books=%d words=%d -> %s' % (len(books), total, out))
    if missing:
        print('INCOMPLETE:')
        for m in missing:
            print('  ' + m)
        sys.exit(1)


if __name__ == '__main__':
    main()
