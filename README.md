# see-website
珊蒂美語教室 S.E.E - Sandy's Enlighten English Learning Center website

Site: https://xn--jdyy4wx1d1rh.com/ (IDN: 珊蒂美語.com)

## Page language rule (`<html lang>`)

Set `<html lang>` to the language of the page's **primary content**, not the
brand name and not the one-off Chinese strings inside it.

- `zh-Hant-TW` — pages whose body content is mostly Traditional Chinese:
  `index.html`, `winter-camp.html`, `phonics.html`, `songs.html`,
  `chatbot-l2.html`, `chatbot-openui.html`, `404.html`.
- `en` — pages that are English-language apps, where any Chinese is a gloss or
  translation of the English being taught: `vocabulary.html`,
  `audiobooks.html`, `abc/index.html`, `abc/cvc.html`.

Two notes so nobody "fixes" this back:

- **Do not use `zh-Hant` or `zh-TW` alone.** Pick `zh-Hant-TW` for Chinese
  pages; mixing the two spellings across the site is what the consistency
  check is for.
- **`vocabulary.html` and `audiobooks.html` are English pages** even though
  they display Chinese. Each vocabulary card shows an English word, an English
  example sentence and a Chinese gloss/translation, and the navigation and
  headings are English — so the document language is `en`. Measured on the
  live page, `audiobooks.html` renders 122 English words against 8 Chinese
  characters.

## Social meta and canonical URLs

Every page's `og:url`, `og:image`, `twitter:image` and `<link rel="canonical">`
point at the custom domain, never at the old `github.io` address. The old host
still 301s to the custom domain, so a stale URL does not break the page — but
it does put the wrong URL in a LINE share or a Facebook preview.

`phonics.html` and `chatbot-openui.html` originally had no `og:` tags at all;
they now carry a full set.

## SEO files

`robots.txt` and `sitemap.xml` live at the site root. The sitemap lists the
ten public pages on the custom domain only. `index.html` carries an
`EducationalOrganization` JSON-LD block (address, phones, geocoded geo point).
