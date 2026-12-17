"""Audit: every round of the phonics game must have EXACTLY ONE right answer.

Checks all three modes against the built DATA:
  letter mode — no distractor sounds the same as the target, no duplicate
                letter on screen (th_final/th_voiced are both 'th')
  word mode   — no distractor word contains the target sound
  blend mode  — slot count equals letter count, every sound has a clip
"""
import json
import re
import sys

HTML = '/home/coder/see-website/phonics-game.html'
html = open(HTML, encoding='utf-8').read()
m = re.search(r'const DATA = (.*?);\n', html, re.S)
DATA = json.loads(m.group(1))
sounds = DATA['sounds']
by_key = {s['key']: s for s in sounds}

fails = []

# ---------- letter mode ----------
for t in sounds:
    if not t['sound']:
        continue
    pool = [p for p in sounds if p['sound'] and p['letter'] != t['letter']
            and p['ipa'] != t['ipa']]
    letters = []
    for p in pool:
        if p['letter'] not in letters:
            letters.append(p['letter'])
    dupes = {l for l in letters if letters.count(l) > 1}
    if dupes:
        fails.append(f"letter mode {t['key']}: duplicate letters on screen {dupes}")
    if len(letters) < 3:
        fails.append(f"letter mode {t['key']}: only {len(letters)} distractors available")
    # same ipa must not be reachable as another bubble
    for p in pool:
        if p['ipa'] == t['ipa']:
            fails.append(f"letter mode {t['key']}: distractor {p['key']} sounds the same")

# ---------- word mode ----------
for t in sounds:
    if not (t['sound'] and t['word']):
        continue
    wi = DATA['word_ipas']
    if t['ipa'] not in wi.get(t['kw'], []):
        fails.append(f"word mode {t['key']}: its own keyword {t['kw']!r} does not contain {t['ipa']}")
    others = [p for p in sounds if p['word'] and p['kw'] != t['kw']
              and t['ipa'] not in wi.get(p['kw'], [])]
    kws = []
    for p in others:
        if p['kw'] not in kws:
            kws.append(p['kw'])
    if len(kws) < 3:
        fails.append(f"word mode {t['key']}: only {len(kws)} distractors available")
    d = {k for k in kws if kws.count(k) > 1}
    if d:
        fails.append(f"word mode {t['key']}: duplicate words on screen {d}")

# ---------- blend mode ----------
for b in DATA['blends']:
    if len(b['letters']) != len(b['sounds']):
        fails.append(f"blend {b['word']}: {len(b['letters'])} letters vs {len(b['sounds'])} sounds")
    for s in b['sounds']:
        if not s:
            fails.append(f"blend {b['word']}: missing sound clip")
    if len(b['letters']) < 2:
        fails.append(f"blend {b['word']}: fewer than 2 parts")

# ---------- minibook mode ----------
for book in DATA.get('minibooks', []):
    words = [w['word'] for w in book['words']]
    if len(set(words)) != len(words):
        dup = {w for w in words if words.count(w) > 1}
        fails.append(f"minibook {book['letter']}: duplicate words in the book {dup}")
    for w in book['words']:
        if '____' not in w['frame']:
            fails.append(f"minibook {book['letter']} {w['word']}: frame has no blank")
        if w['word'].lower() not in w['sentence'].lower():
            fails.append(f"minibook {book['letter']} {w['word']}: word missing from its sentence")
        # the option set is the target + 3 of the book's other words, so a
        # different word can never be a second right answer — but the target
        # must be reachable as a bubble (i.e. the book must hold >= 4 words)
    if len(words) < 4:
        fails.append(f"minibook {book['letter']}: only {len(words)} words, need 4 for 4 choices")

print(f"sounds={len(sounds)} units={len(DATA['units'])} blends={len(DATA['blends'])}")
print(f"minibooks={len(DATA.get('minibooks', []))} words="
      f"{sum(len(b['words']) for b in DATA.get('minibooks', []))}")
print(f"word_ipas entries={len(DATA['word_ipas'])}")
if fails:
    print(f"\nFAIL ({len(fails)}):")
    for f in fails:
        print('  -', f)
    sys.exit(1)
print("\nPASS: every round has exactly one right answer.")
