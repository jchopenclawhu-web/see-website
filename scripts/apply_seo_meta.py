#!/usr/bin/env python3
"""T1 + T6(head part) + T8: repoint social meta to the custom domain, add
canonical tags, add missing og/twitter tags, standardise <html lang>.

Run from the repo root. Idempotent.
"""
import re
from pathlib import Path

ROOT = Path('/home/coder/see-website')
HOST = 'https://xn--jdyy4wx1d1rh.com'

# page path -> (canonical url path, og:title, og:description)
PAGES = {
    'index.html':            ('/', None, None),
    'winter-camp.html':      ('/winter-camp.html', None, None),
    'phonics.html':          ('/phonics.html',
                              '自然發音 Phonics | 珊蒂美語教室 S.E.E',
                              '珊蒂美語自然發音 Phonics — 點一下就聽老師的聲音，46 個音加上例字。'),
    'vocabulary.html':       ('/vocabulary.html', None, None),
    'audiobooks.html':       ('/audiobooks.html', None, None),
    'songs.html':            ('/songs.html', None, None),
    'chatbot-l2.html':       ('/chatbot-l2.html', None, None),
    'chatbot-openui.html':   ('/chatbot-openui.html',
                              'AI 英語助教 · 互動卡片 | 珊蒂美語教室 S.E.E',
                              '珊蒂美語 AI 英語助教 — 用互動卡片學英文，隨時問問題、練口說。'),
    'abc/index.html':        ('/abc/', None, None),
    'abc/cvc.html':          ('/abc/cvc.html', None, None),
    '404.html':              ('/404.html', None, None),
}

# pages whose visible UI is English -> keep lang="en"; everything else is
# Traditional Chinese -> zh-Hant-TW
LANG = {
    'index.html': 'zh-Hant-TW',
    'winter-camp.html': 'zh-Hant-TW',
    'phonics.html': 'zh-Hant-TW',
    # vocabulary.html and audiobooks.html are ENGLISH-language apps (English nav,
    # English headings, English content; the Chinese is a gloss/translation of the
    # English being taught). lang="en" was correct - the third-party list had this
    # backwards. Verified by rendered-text count: audiobooks 8 zh chars vs 122 en words.
    'vocabulary.html': 'en',
    'audiobooks.html': 'en',
    'songs.html': 'zh-Hant-TW',
    'chatbot-l2.html': 'zh-Hant-TW',
    'chatbot-openui.html': 'zh-Hant-TW',
    '404.html': 'zh-Hant-TW',
    'abc/index.html': 'en',
    'abc/cvc.html': 'en',
}

IMAGE = f'{HOST}/images/sandy.png'


def set_meta(html, prop, content):
    """Replace a <meta property=...> or <meta name=...> tag's content."""
    pat = re.compile(
        r'<meta\s+(property|name)="%s"\s+content="[^"]*"\s*/?>' % re.escape(prop))
    tag = f'<meta property="{prop}" content="{content}">'
    new, n = pat.subn(tag, html)
    return new, n


def ensure_meta(html, prop, content):
    """Set the tag if present, else insert it right after <head>."""
    new, n = set_meta(html, prop, content)
    if n:
        return new, 'set'
    tag = f'    <meta property="{prop}" content="{content}">\n'
    i = html.find('<head>')
    i = html.find('>', i) + 1
    return html[:i] + '\n' + tag + html[i:], 'added'


def ensure_twitter(html, name, content):
    pat = re.compile(r'<meta\s+name="%s"\s+content="[^"]*"\s*/?>' % re.escape(name))
    tag = f'    <meta name="{name}" content="{content}">\n'
    new, n = pat.subn(tag, html)
    if n:
        return new, 'set'
    i = html.find('<head>')
    i = html.find('>', i) + 1
    return html[:i] + '\n' + tag + html[i:], 'added'


def canonical_for(path):
    return f'{HOST}/' if path == '/' else f'{HOST}{path}'


def apply(rel, url_path, og_title, og_desc):
    p = ROOT / rel
    html = p.read_text(encoding='utf-8')
    before = html

    # --- T8: html lang ---
    m = re.search(r'<html\s+lang="([^"]*)"([^>]*)>', html)
    if m:
        want = LANG[rel]
        if m.group(1) != want:
            html = html[:m.start()] + f'<html lang="{want}"{m.group(2)}>' + html[m.end():]

    # --- T1: og:url / og:image / twitter:image ---
    html, _ = set_meta(html, 'og:url', canonical_for(url_path))
    html, _ = set_meta(html, 'og:image', IMAGE)
    html, _ = set_meta(html, 'twitter:image', IMAGE)

    # --- T6: canonical ---
    canon = f'    <link rel="canonical" href="{canonical_for(url_path)}">\n'
    if 'rel="canonical"' in html:
        html = re.sub(r'\s*<link rel="canonical"[^>]*>', '', html)
    i = html.find('</head>')
    html = html[:i] + canon + html[i:]

    # --- T1: pages that had NO og/twitter tags at all ---
    if 'property="og:' not in before:
        title = og_title
        desc = og_desc
        if not title:
            t = re.search(r'<title>(.*?)</title>', html, re.S)
            title = t.group(1).strip() if t else ''
        if not desc:
            d = re.search(r'<meta name="description" content="([^"]*)"', html)
            desc = d.group(1) if d else ''
        html, _ = ensure_meta(html, 'og:type', 'website')
        html, _ = ensure_meta(html, 'og:site_name', '珊蒂美語教室 S.E.E')
        html, _ = ensure_meta(html, 'og:title', title)
        html, _ = ensure_meta(html, 'og:description', desc)
        html, _ = ensure_meta(html, 'og:url', canonical_for(url_path))
        html, _ = ensure_meta(html, 'og:image', IMAGE)
        html, _ = ensure_meta(html, 'og:locale', 'zh_TW')
        html, _ = ensure_twitter(html, 'twitter:card', 'summary_large_image')
        html, _ = ensure_twitter(html, 'twitter:title', title)
        html, _ = ensure_twitter(html, 'twitter:description', desc)
        html, _ = ensure_twitter(html, 'twitter:image', IMAGE)

    if html != before:
        p.write_text(html, encoding='utf-8')
        return 'changed'
    return 'unchanged'


if __name__ == '__main__':
    for rel, (path, t, d) in PAGES.items():
        print(f'{rel:22s} {apply(rel, path, t, d)}')
