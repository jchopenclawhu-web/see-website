#!/usr/bin/env python3
"""Build phonics-game.html — a Duolingo-ABC-style listening game for SEE.

Three tap-only modes (NO microphone, because an isolated phoneme cannot be
graded honestly — see skill `phonics-drill-scoring`):

  1. 泡泡音  hear a sound, pop the bubble with the letter that makes it
  2. 例字    hear a sound, pop the bubble whose word CONTAINS that sound
  3. 拼一拼  hear the phonemes of a word, tap the letters in order to spell it

Everything is tap-based, so every round has exactly one checkable answer.
Audio comes from the existing recorded clips (Uncle John's voice) under
audio/phonics/. Sound effects are synthesised in the browser (WebAudio),
so there are no extra asset files to ship.

Data tables are imported from build_phonics_page.py so the game and the
sound board can never drift apart.

Every round is guaranteed exactly ONE correct answer:
  * 泡泡音 — a distractor letter never has the same sound as the target
    (/k/ can be spelled c, k or ck, so only one of them is ever on screen)
    and never has the same letter (th_final and th_voiced are both 'th').
  * 例字   — a distractor word never CONTAINS the target sound, checked
    with the phonics board's own MARK patterns.
  * 拼一拼 — a word is decomposed into the same letter teams the board
    teaches; split digraphs (a_e) are excluded because one sound there
    needs two letters, so slots and letters would not line up.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_phonics_page import (SHORT_V, CONS, DIGRAPHS, LONG, SECTIONS,
                                MARK, mark_word)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'phonics-game.html')
MINIBOOKS = os.path.join(ROOT, 'data', 'minibooks.json')

ROWS = {'short': SHORT_V, 'cons': CONS, 'digraph': DIGRAPHS, 'long': LONG}

# letters that only ever appear as a team — never offered alone as a
# letter bubble, they are taught as one sound
TEAM_ONLY = {'sh', 'ch', 'th', 'ck', 'qu', 'wh'}

# Two spellings share a sound, so the word picks the exact one:
# 'this' is the voiced th, 'bath' the unvoiced one.
TH_SPLIT = {'bath': 'th_final', 'this': 'th_voiced'}

# Letter teams, longest first. The spelling is what the child taps; the
# sound is the clip that plays.
TEAMS = [
    ('a_e', 'a_e'), ('i_e', 'i_e'), ('o_e', 'o_e'), ('u_e', 'u_e'),
    ('ee', 'ee'), ('oo', 'oo'), ('ar', 'ar'), ('or', 'or'), ('er', 'er'),
    ('oy', 'oy'), ('ou', 'ou'), ('aw', 'aw'),
    ('sh', 'sh'), ('ch', 'ch'), ('ng', 'ng'), ('ck', 'ck'),
    ('qu', 'qu'), ('wh', 'wh'), ('th', 'th'),
]

# Split digraphs are two letters for one sound. They are excluded from the
# blend mode (slot count would not match letter count) and they get their
# own containment pattern, because the board marks them as a pair:
# 'cake' holds /eɪ/, 'at' does not.
SPLIT = {'a_e', 'i_e', 'o_e', 'u_e'}
CONTAINS = {
    'a_e': r'a\w*e$', 'i_e': r'i\w*e$', 'o_e': r'o\w*e$', 'u_e': r'u\w*e$',
}


def contains_sound(word, key):
    """Does `word` contain the sound `key`, per the board's own marking?"""
    pat = CONTAINS.get(key, MARK.get(key, re.escape(key)))
    return re.search(pat, word, re.IGNORECASE) is not None


def has_split_digraph(word):
    for key, pat in CONTAINS.items():
        if re.search(pat, word, re.IGNORECASE):
            return True
    return False


def collect():
    """One record per sound, with the assets that actually exist."""
    out = []
    for key, title, note in SECTIONS:
        for ipa, letter, kw, sec, sf, wf in ROWS[key]:
            snd = f'audio/phonics/sounds/{sf}.mp3'
            wrd = f'audio/phonics/words/{wf}.mp3'
            out.append({
                'key': sf,
                'section': key,
                'section_title': title,
                'ipa': ipa,
                'letter': letter,
                'kw': kw,
                'kw_html': mark_word(kw, sf),
                'sound': snd if os.path.exists(os.path.join(ROOT, snd)) else None,
                'word': wrd if os.path.exists(os.path.join(ROOT, wrd)) else None,
                'team': letter in TEAM_ONLY,
            })
    return out


def build_word_ipas(sounds):
    """{word: the ipas that word contains}, using the board's MARK patterns.

    Over-inclusive on purpose (the letter 'a' in 'car' counts as the short
    a). That only ever removes a distractor, never adds a wrong answer.
    """
    out = {}
    for s in sounds:
        for t in sounds:
            if contains_sound(s['kw'], t['key']):
                out.setdefault(s['kw'], set()).add(t['ipa'])
    return {w: sorted(v) for w, v in out.items()}


def build_units(sounds):
    """Units of five sounds, in teaching order (HOP: vowels -> consonants ->
    digraphs -> long vowels). A unit is a Duolingo-ABC-style level node."""
    units, cur = [], []
    for s in sounds:
        cur.append(s)
        if len(cur) == 5:
            units.append(cur)
            cur = []
    if cur:
        units.append(cur)
    return units


def decompose(word, sounds):
    """Split a word into the letter teams the board teaches.

    Returns [(spelling, sound_key), ...] or None if a part has no clip or
    the word uses a split digraph.
    """
    by_letter = {s['letter']: s['key'] for s in sounds if s['sound']}
    if has_split_digraph(word):
        return None
    parts, i = [], 0
    while i < len(word):
        for sp, key in TEAMS:
            if word.startswith(sp, i):
                if key == 'th':
                    key = TH_SPLIT.get(word, 'th_final')
                parts.append((sp, key))
                i += len(sp)
                break
        else:
            ch = word[i]
            key = by_letter.get(ch)
            if key is None:
                return None
            parts.append((ch, key))
            i += 1
    return parts


def build_blend_words(sounds):
    """Words whose every sound has its own clip, so the blend mode can play
    the phonemes one at a time and the child can spell the word."""
    by_key = {s['key']: s for s in sounds}
    words, seen = [], set()
    for s in sounds:
        if not s['word']:
            continue
        parts = decompose(s['kw'], sounds)
        if not parts or len(parts) < 2:
            continue
        if any(by_key.get(k) is None or not by_key[k]['sound'] for _sp, k in parts):
            continue
        w = s['kw']
        if w in seen:
            continue
        seen.add(w)
        words.append({
            'word': w,
            'audio': s['word'],
            'letters': [sp for sp, _k in parts],
            'sounds': [by_key[k]['sound'] for _sp, k in parts],
            'key': s['key'],
        })
    return words


def build_minibooks():
    """The classroom minibooks, with the sentence audio that backs them.

    Each book is one letter sound and seven words in a fixed sentence
    frame ("This is a ____."). The game plays the sentence and the child
    taps the word that fills the frame.

    Audio is one clip per word: the full sentence, built by
    build_minibook_audio.py. A word whose clip is missing is dropped, so a
    half-built book never reaches the page.
    """
    if not os.path.exists(MINIBOOKS):
        return []
    raw = json.load(open(MINIBOOKS, encoding='utf-8'))
    out = []
    for b in raw.get('books', []):
        words = []
        for w in b.get('words', []):
            rel = 'audio/minibooks/%s/%s.mp3' % (b['letter'], slug(w['word']))
            if not os.path.exists(os.path.join(ROOT, rel)):
                continue
            words.append({
                'word': w['word'],
                'sentence': w['sentence'],
                'frame': w['frame'],
                'audio': rel,
            })
        if words:
            out.append({
                'letter': b['letter'],
                'taught': bool(b.get('taught')),
                'words': words,
            })
    return out


def slug(word):
    s = re.sub(r'[^a-z0-9]+', '-', word.lower()).strip('-')
    return s or 'word'


def main():
    sounds = collect()
    units = build_units(sounds)
    blends = build_blend_words(sounds)
    word_ipas = build_word_ipas(sounds)
    minibooks = build_minibooks()

    bad = [b['word'] for b in blends if len(b['letters']) != len(b['sounds'])]
    if bad:
        raise SystemExit(f'blend words with slot mismatch: {bad}')

    data = {
        'sounds': sounds,
        'units': [[s['key'] for s in u] for u in units],
        'blends': blends,
        'word_ipas': word_ipas,
        'minibooks': minibooks,
        'sections': [{'key': k, 'title': t, 'note': n} for k, t, n in SECTIONS],
    }
    data_json = json.dumps(data, ensure_ascii=False)

    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'phonics_game_template.html'), encoding='utf-8').read()
    html = tpl.replace('/*__DATA__*/', data_json)
    with open(PAGE, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'{PAGE}: {len(sounds)} sounds, {len(units)} units, {len(blends)} blend words')


if __name__ == '__main__':
    main()
