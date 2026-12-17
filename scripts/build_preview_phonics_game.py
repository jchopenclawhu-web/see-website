#!/usr/bin/env python3
"""Rebuild the reviewable preview copy of the phonics game.

The preview lives at /previews/phonics-game/ on the public domain, so it
needs root-absolute paths for the audio and the sibling pages (the game
page is otherwise relative and would break under the subpath), plus the
OG/canonical block so a shared link renders as the site.
"""
import os

ROOT = '/home/coder/see-website'
DST = os.path.join(ROOT, 'previews', 'phonics-game')

OG = (
    '<meta property="og:type" content="website">\n'
    '<meta property="og:site_name" content="珊蒂美語 S.E.E">\n'
    '<meta property="og:locale" content="zh_TW">\n'
    '<meta property="og:title" content="發音遊戲 Phonics Game | 珊蒂美語 S.E.E">\n'
    '<meta property="og:description" content="聽聲音、點泡泡、拼單字。給 Pre-K 到 Level 1 的孩子玩。">\n'
    '<meta property="og:url" content="https://xn--jdyy4wx1d1rh.com/previews/phonics-game/">\n'
    '<meta property="og:image" content="https://xn--jdyy4wx1d1rh.com/images/sandy.png">\n'
    '<meta name="twitter:card" content="summary_large_image">\n'
    '<meta name="twitter:image" content="https://xn--jdyy4wx1d1rh.com/images/sandy.png">\n'
    '<link rel="canonical" href="https://xn--jdyy4wx1d1rh.com/previews/phonics-game/">\n'
)

PAGES = ['index.html', 'vocabulary.html', 'phonics.html', 'phonics-game.html',
         'audiobooks.html', 'songs.html', 'winter-camp.html']


def main():
    os.makedirs(DST, exist_ok=True)
    html = open(os.path.join(ROOT, 'phonics-game.html'), encoding='utf-8').read()

    html = html.replace('"audio/phonics/', '"/audio/phonics/')
    html = html.replace('"audio/minibooks/', '"/audio/minibooks/')
    for p in PAGES:
        html = html.replace('href="%s"' % p, 'href="/%s"' % p)
    html = html.replace('<link rel="icon" href="/favicon.ico" sizes="any">',
                        OG + '<link rel="icon" href="/favicon.ico" sizes="any">')

    with open(os.path.join(DST, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(html)

    print('preview bytes:', len(html))
    print('absolute audio refs:', html.count('"/audio/phonics/'))
    print('relative audio left:', html.count('"audio/phonics/'))
    print('og tags:', html.count('og:'), 'canonical:', html.count('rel="canonical"'))


if __name__ == '__main__':
    main()
