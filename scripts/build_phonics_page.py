#!/usr/bin/env python3
"""Build phonics.html — tap-to-hear sound board from /home/coder/see-phonics-models.

Reads the recorded model clips (Chun's voice), converts them to mp3 under
audio/phonics/{sounds,words}/, and writes a page where every one of the 46 sounds
is a tile: tap the tile to hear the sound, tap the small 字 chip to hear the word.

Sounds without a recording yet render as a greyed "錄音中" tile, so the board keeps
its full shape and fills in as takes land.
"""
import json
import os
import re
import shutil
import subprocess

SRC = '/home/coder/see-phonics-models'
ROOT = '/home/coder/see-website'
OUT_AUDIO = os.path.join(ROOT, 'audio', 'phonics')
PAGE = os.path.join(ROOT, 'phonics.html')

# (ipa, letter shown, keyword, section, sound file, word file)
SHORT_V = [
    ('/æ/', 'a', 'at', 'short', 'a', 'at'),
    ('/ɪ/', 'i', 'it', 'short', 'i', 'it'),
    ('/ɑ/', 'o', 'hot', 'short', 'o', 'hot'),
    ('/ʌ/', 'u', 'up', 'short', 'u', 'up'),
    ('/ɛ/', 'e', 'egg', 'short', 'e', 'egg'),
]
CONS = [
    ('/b/', 'b', 'bat', 'cons', 'b', 'bat'),
    ('/k/', 'c', 'cat', 'cons', 'c', 'cat'),
    ('/d/', 'd', 'dog', 'cons', 'd', 'dog'),
    ('/f/', 'f', 'off', 'cons', 'f', 'off'),
    ('/g/', 'g', 'go', 'cons', 'g', 'go'),
    ('/h/', 'h', 'hat', 'cons', 'h', 'hat'),
    ('/dʒ/', 'j', 'jet', 'cons', 'j', 'jet'),
    ('/k/', 'k', 'kid', 'cons', 'k', 'kid'),
    ('/l/', 'l', 'ball', 'cons', 'l', 'ball'),
    ('/m/', 'm', 'ram', 'cons', 'm', 'ram'),
    ('/n/', 'n', 'sun', 'cons', 'n', 'sun'),
    ('/p/', 'p', 'pig', 'cons', 'p', 'pig'),
    ('/kw/', 'q', 'queen', 'cons', 'q', 'queen'),
    ('/r/', 'r', 'car', 'cons', 'r', 'car'),
    ('/s/', 's', 'bus', 'cons', 's', 'bus'),
    ('/t/', 't', 'top', 'cons', 't', 'top'),
    ('/v/', 'v', 'save', 'cons', 'v', 'save'),
    ('/w/', 'w', 'web', 'cons', 'w', 'web'),
    ('/ks/', 'x', 'box', 'cons', 'x', 'box'),
    ('/j/', 'y', 'yes', 'cons', 'y', 'yes'),
    ('/z/', 'z', 'buzz', 'cons', 'z', 'buzz'),
]
DIGRAPHS = [
    ('/ʃ/', 'sh', 'wish', 'digraph', 'sh', 'wish'),
    ('/tʃ/', 'ch', 'much', 'digraph', 'ch', 'much'),
    ('/θ/', 'th', 'bath', 'digraph', 'th_final', 'bath'),
    ('/ð/', 'th', 'this', 'digraph', 'th_voiced', 'this'),
    ('/ŋ/', 'ng', 'king', 'digraph', 'ng', 'king'),
    ('/k/', 'ck', 'duck', 'digraph', 'ck', 'duck'),
    ('/kw/', 'qu', 'quick', 'digraph', 'qu', 'quick'),
    ('/w/', 'wh', 'when', 'digraph', 'wh', 'when'),
]
LONG = [
    ('/eɪ/', 'a_e', 'cake', 'long', 'a_e', 'cake'),
    ('/iː/', 'ee', 'tree', 'long', 'ee', 'tree'),
    ('/aɪ/', 'i_e', 'bike', 'long', 'i_e', 'bike'),
    ('/oʊ/', 'o_e', 'bone', 'long', 'o_e', 'bone'),
    ('/juː/', 'u_e', 'cube', 'long', 'u_e', 'cube'),
    ('/uː/', 'oo', 'moon', 'long', 'oo', 'moon'),
    ('/ɑr/', 'ar', 'car', 'long', 'ar', 'car'),
    ('/ɔr/', 'or', 'for', 'long', 'or', 'for'),
    ('/ɜr/', 'er', 'her', 'long', 'er', 'her'),
    ('/ɔɪ/', 'oy', 'boy', 'long', 'oy', 'boy'),
    ('/aʊ/', 'ou', 'out', 'long', 'ou', 'out'),
    ('/ɔː/', 'aw', 'saw', 'long', 'aw', 'saw'),
]

SECTIONS = [
    ('short', '短母音 Short Vowels', '先學這五個 — 所有 CVC 字的骨幹'),
    ('cons', '子音 Consonants', 'b 到 z，一個音一個音'),
    ('digraph', '雙字母 Digraphs', 'sh ch th ng ck qu wh'),
    ('long', '長母音 Long Vowels & Vowel Teams', 'Level 1–2'),
]


# which letters of the keyword carry the sound being taught
MARK = {
    'a': r'a', 'i': r'i', 'o': r'o', 'u': r'u', 'e': r'e',
    'b': r'b', 'c': r'c', 'd': r'd', 'g': r'g', 'h': r'h', 'j': r'j',
    'k': r'k', 'm': r'm', 'n': r'n', 'p': r'p', 'r': r'r', 's': r's',
    't': r't', 'v': r'v', 'w': r'w', 'y': r'y',
    'f': r'f+', 'l': r'l+', 'z': r'z+', 'q': r'qu', 'x': r'x',
    'sh': r'sh', 'ch': r'ch', 'th_final': r'th', 'th_voiced': r'th',
    'ng': r'ng', 'ck': r'ck', 'qu': r'qu', 'wh': r'wh',
    # split digraphs: the vowel and the final e are both part of the pattern
    'a_e': r'a|e$', 'i_e': r'i|e$', 'o_e': r'o|e$', 'u_e': r'u|e$',
    'ee': r'ee', 'oo': r'oo', 'ar': r'ar', 'or': r'or', 'er': r'er',
    'oy': r'oy', 'ou': r'ou', 'aw': r'aw',
}


def mark_word(word, key):
    return re.sub(f'({MARK[key]})', r'<em class="mk">\1</em>', word)


def to_mp3(src, dst, gain=1.0):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src,
                    '-af', f'volume={gain}', '-c:a', 'libmp3lame', '-b:a', '96k',
                    '-ar', '44100', '-ac', '1', dst], check=True)


def main():
    os.makedirs(os.path.join(OUT_AUDIO, 'sounds'), exist_ok=True)
    os.makedirs(os.path.join(OUT_AUDIO, 'words'), exist_ok=True)
    have_s, have_w = set(), set()
    for row in (SHORT_V, CONS, DIGRAPHS, LONG):
        for _ipa, _letter, _kw, _sec, sf, wf in row:
            s_src = os.path.join(SRC, 'sounds', sf + '.wav')
            if os.path.exists(s_src):
                to_mp3(s_src, os.path.join(OUT_AUDIO, 'sounds', sf + '.mp3'))
                have_s.add(sf)
            w_src = os.path.join(SRC, 'words', wf + '.wav')
            if os.path.exists(w_src):
                to_mp3(w_src, os.path.join(OUT_AUDIO, 'words', wf + '.mp3'))
                have_w.add(wf)

    tiles = []
    for key, title, note in SECTIONS:
        cards = []
        rows = {'short': SHORT_V, 'cons': CONS, 'digraph': DIGRAPHS, 'long': LONG}[key]
        for ipa, letter, kw, _sec, sf, wf in rows:
            if sf in have_s:
                word_btn = (f'<button class="word-chip" data-src="audio/phonics/words/{wf}.mp3">▶ 例字</button>'
                            if wf in have_w else '')
                cards.append(
                    f'<div class="tile" data-src="audio/phonics/sounds/{sf}.mp3">'
                    f'<span class="letter">{letter}</span>'
                    f'<span class="kw">{mark_word(kw, sf)}</span>{word_btn}</div>')
            else:
                cards.append(
                    f'<div class="tile pending">'
                    f'<span class="letter">{letter}</span>'
                    f'<span class="kw">{mark_word(kw, sf)}</span><span class="chip-pending">錄音中</span></div>')
        tiles.append(f'<section class="group"><div class="group-head"><h2>{title}</h2>'
                      f'<p>{note}</p></div><div class="grid">{"".join(cards)}</div></section>')

    ready = len(have_s)
    total = len(SHORT_V) + len(CONS) + len(DIGRAPHS) + len(LONG)

    html = f'''<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="珊蒂美語 自然發音 Phonics — 點一下就聽老師的聲音，46 個音加上例字。">
    <link rel="canonical" href="https://xn--jdyy4wx1d1rh.com/phonics.html">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="珊蒂美語教室 S.E.E">
    <meta property="og:title" content="自然發音 Phonics | 珊蒂美語教室 S.E.E">
    <meta property="og:description" content="珊蒂美語自然發音 Phonics — 點一下就聽老師的聲音，46 個音加上例字。">
    <meta property="og:url" content="https://xn--jdyy4wx1d1rh.com/phonics.html">
    <meta property="og:image" content="https://xn--jdyy4wx1d1rh.com/images/sandy.png">
    <meta property="og:locale" content="zh_TW">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="自然發音 Phonics | 珊蒂美語教室 S.E.E">
    <meta name="twitter:description" content="珊蒂美語自然發音 Phonics — 點一下就聽老師的聲音，46 個音加上例字。">
    <meta name="twitter:image" content="https://xn--jdyy4wx1d1rh.com/images/sandy.png">
    <link rel="icon" href="/favicon.ico" sizes="any">
    <link rel="icon" type="image/png" sizes="64x64" href="/favicon-64.png">
    <link rel="apple-touch-icon" href="/apple-touch-icon.png">
    <title>自然發音 Phonics | 珊蒂美語 S.E.E</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@300;400;500;700&family=Caveat:wght@400;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --primary-brown: #766448;
            --accent-gold: #8C6A2C;
            --light-beige: #F7F4EE;
            --dark-text: #333;
            --white: #fff;
            --focus-halo: #F7F4EE;
            --focus-edge: #2C2416;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Noto Sans TC', sans-serif; line-height: 1.6; color: var(--dark-text); background: #F7F4EE; }}
        nav {{ background: var(--white); box-shadow: 0 2px 5px rgba(0,0,0,0.1); position: sticky; top: 0; z-index: 1000; }}
        .nav-container {{ max-width: 1200px; margin: 0 auto; padding: 1rem 2rem; display: flex; align-items: center; justify-content: space-between; }}
        .logo {{ font-family: 'Playfair Display', serif; font-size: 1.4rem; color: var(--primary-brown); text-decoration: none; font-weight: 700; }}
        .logo span {{ color: var(--accent-gold); font-size: 1rem; }}
        .nav-links {{ display: flex; gap: 2rem; list-style: none; }}
        .nav-links a {{ text-decoration: none; color: var(--dark-text); font-weight: 500; }}
        .nav-links a:hover, .nav-links a[aria-current="page"] {{ color: var(--primary-brown); }}
        .menu-toggle {{ display: none; background: none; border: none; font-size: 1.5rem; cursor: pointer; color: var(--primary-brown); }}
        .hero {{ background: linear-gradient(135deg, var(--primary-brown) 0%, var(--accent-gold) 100%); color: var(--white); padding: 3.5rem 2rem; text-align: center; }}
        .hero h1 {{ font-size: 2.4rem; margin-bottom: 0.4rem; }}
        .hero p {{ font-size: 1.1rem; color: #F7F4EE; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 2.5rem 2rem 4rem; }}
        .intro {{ background: var(--white); border-radius: 10px; padding: 1.25rem 1.5rem; margin-bottom: 2rem; border-left: 4px solid var(--accent-gold); }}
        .intro p {{ font-size: 0.98rem; color: #555; }}
        .intro strong {{ color: var(--primary-brown); }}
        .group {{ margin-bottom: 2.5rem; }}
        .group-head h2 {{ font-family: 'Playfair Display', serif; font-size: 1.4rem; color: var(--primary-brown); }}
        .group-head p {{ font-size: 0.9rem; color: #777; margin-bottom: 1rem; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 0.9rem; }}
        .tile {{ background: var(--white); border-radius: 12px; padding: 1rem 0.9rem; border: 1px solid rgba(118,100,72,0.18);
                 box-shadow: 0 3px 6px rgba(0,0,0,0.06); cursor: pointer; text-align: center; transition: transform .15s, box-shadow .15s; user-select: none; }}
        .tile:hover {{ transform: translateY(-2px); box-shadow: 0 8px 14px rgba(0,0,0,0.12); }}
        .tile.playing {{ border-color: var(--accent-gold); box-shadow: 0 0 0 3px rgba(140,106,44,0.25); }}
        .tile .letter {{ display: block; font-family: 'Caveat', cursive; font-size: 2.1rem; color: var(--primary-brown); line-height: 1.15; }}
        .tile .kw {{ display: block; font-size: 1.02rem; color: #b0a99b; font-weight: 400; }}
        .tile .kw .mk {{ font-style: normal; color: var(--primary-brown); font-weight: 700;
                          background: #EFE3CC; border-radius: 5px; padding: 0 4px; }}
        .word-chip {{ margin-top: 0.5rem; font-family: 'Noto Sans TC', sans-serif; font-size: 0.78rem; padding: 0.2rem 0.55rem;
                       border-radius: 999px; border: 1px solid rgba(118,100,72,0.35); background: #F7F4EE; color: var(--primary-brown); cursor: pointer; }}
        .word-chip:hover {{ background: var(--white); }}
        .tile.pending {{ opacity: 0.45; cursor: default; }}
        .chip-pending {{ display: inline-block; margin-top: 0.5rem; font-size: 0.75rem; color: #999; }}
        footer {{ background: var(--primary-brown); color: #F7F4EE; text-align: center; padding: 1.5rem; font-size: 0.9rem; }}
        @media (max-width: 768px) {{
            .nav-links {{ display: none; position: absolute; top: 100%; left: 0; width: 100%; background: rgba(118,100,72,0.98);
                          flex-direction: column; padding: 1rem; gap: 1rem; }}
            .nav-links.active {{ display: flex; }}
            .nav-links a {{ color: #F7F4EE; }}
            .menu-toggle {{ display: block; }}
            .grid {{ grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); }}
        }}
    </style>
</head>
<body>
    <nav>
        <div class="nav-container">
            <a href="index.html" class="logo">珊蒂美語 <span>S.E.E</span></a>
            <button class="menu-toggle" aria-label="Menu">☰</button>
            <ul class="nav-links">
                <li><a href="index.html">首頁</a></li>
                <li><a href="vocabulary.html">單字表</a></li>
                <li><a href="phonics.html" aria-current="page">自然發音</a></li>
                <li><a href="audiobooks.html">有聲書</a></li>
                <li><a href="songs.html">每月歌曲</a></li>
            </ul>
        </div>
    </nav>

    <section class="hero">
        <h1>自然發音 Phonics</h1>
        <p>點一下就聽老師的聲音 · Tap a sound to hear it</p>
    </section>

    <div class="container">
        <div class="intro">
            <p><strong>怎麼用：</strong>點方塊聽發音，點 <strong>字</strong> 聽例字。老師念一次，學生跟著念一次。
            已錄製 <strong>{ready}</strong> / {total} 個音。</p>
        </div>
        {"".join(tiles)}
        <p style="text-align:center;color:#999;font-size:.85rem;margin-top:1.5rem;">錄音：Uncle John 老師 · 珊蒂美語 S.E.E</p>
    </div>

    <footer>© 2026 珊蒂美語 Sandy's Enlighten English Learning Center</footer>

    <script>
        const audio = new Audio();
        audio.preload = 'none';
        let current = null;
        function play(el, src) {{
            if (current) current.classList.remove('playing');
            current = el;
            el.classList.add('playing');
            audio.src = src;
            audio.play().catch(() => el.classList.remove('playing'));
            audio.onended = () => el.classList.remove('playing');
        }}
        document.querySelectorAll('.tile[data-src]').forEach(tile => {{
            tile.addEventListener('click', e => play(tile, tile.dataset.src));
            const chip = tile.querySelector('.word-chip');
            if (chip) chip.addEventListener('click', e => {{
                e.stopPropagation();
                play(tile, chip.dataset.src);
            }});
        }});
        document.querySelector('.menu-toggle').addEventListener('click', () =>
            document.querySelector('.nav-links').classList.toggle('active'));
    </script>
</body>
</html>
'''
    with open(PAGE, 'w') as f:
        f.write(html)
    print(f'{PAGE}: {ready}/{total} sounds playable, {len(have_w)} words')


if __name__ == '__main__':
    main()
