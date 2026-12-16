#!/usr/bin/env python3
"""Phoneme-level check of letter sounds and student recordings, using the wav2vec2 IPA
recogniser that OpenLetterSounds uses (Apache-2.0, ONNX).

This is the tool SEE was missing: whisper cannot name an isolated phoneme, which is why
the Dec-13 cut had to guess labels from acoustic signatures and got them wrong. This
recogniser outputs IPA, so a clip can be checked against the sound it claims to be, and
a student's recording can be scored against a target sound.

Model: onnx-community/wav2vec2-lv-60-espeak-cv-ft-ONNX (Apache-2.0), same as
https://github.com/purplecomputerorg/openlettersounds (recognize.py).

Usage:
  check_phonemes.py clips b.mp3 c.mp3 ...      # what does the recogniser hear?
  check_phonemes.py --score clip.wav /b/      # how close is this to the target sound?
"""
import json
import os
import sys
import urllib.request

import numpy as np

REPO = 'https://huggingface.co/onnx-community/wav2vec2-lv-60-espeak-cv-ft-ONNX/resolve/main'
DIR = os.path.expanduser('~/.hermes/cache/phoneme-model')
RATE = 16000
SPECIAL = ('<pad>', '<s>', '</s>', '<unk>')

# SEE's board: what each tile should sound like. 'c' is /k/ in this curriculum.
TARGET = {
    'a': 'æ', 'e': 'ɛ', 'i': 'ɪ', 'o': 'ɑ', 'u': 'ʌ',
    'b': 'b', 'c': 'k', 'd': 'd', 'f': 'f', 'g': 'ɡ', 'h': 'h',
    'j': 'dʒ', 'k': 'k', 'l': 'l', 'm': 'm', 'n': 'n', 'p': 'p',
    'q': 'k', 'r': 'ɹ', 's': 's', 't': 't', 'v': 'v', 'w': 'w',
    'x': 'k', 'y': 'j', 'z': 'z',
}
# IPA -> how whisper spells it, for human-readable output
IPA_NAME = {
    'æ': '/æ/ (short a)', 'ɛ': '/ɛ/ (short e)', 'ɪ': '/ɪ/ (short i)',
    'ɑ': '/ɑ/ (short o)', 'ʌ': '/ʌ/ (short u)', 'b': '/b/', 'k': '/k/',
    'd': '/d/', 'f': '/f/', 'ɡ': '/ɡ/', 'h': '/h/', 'dʒ': '/dʒ/',
    'l': '/l/', 'm': '/m/', 'n': '/n/', 'p': '/p/', 'ɹ': '/ɹ/',
    's': '/s/', 't': '/t/', 'v': '/v/', 'w': '/w/', 'j': '/j/', 'z': '/z/',
    'ʃ': '/ʃ/', 'tʃ': '/tʃ/', 'θ': '/θ/', 'ð': '/ð/', 'ŋ': '/ŋ/',
    'aʊ': '/aʊ/', 'aɪ': '/aɪ/', 'eɪ': '/eɪ/', 'oʊ': '/oʊ/', 'ɔɪ': '/ɔɪ/',
    'ɔ': '/ɔ/', 'ʊ': '/ʊ/', 'ɚ': '/ɚ/', 'ɜ': '/ɜ/', 'ə': '/ə/',
}


def fetch():
    os.makedirs(DIR, exist_ok=True)
    for remote, local in (('onnx/model_int8.onnx', 'model.onnx'), ('vocab.json', 'vocab.json')):
        p = os.path.join(DIR, local)
        if not os.path.exists(p):
            print(f'downloading {local} ...', flush=True)
            urllib.request.urlretrieve(f'{REPO}/{remote}', p)


def load_audio(path):
    import subprocess
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ar', str(RATE), '-ac', '1',
                    '-f', 'f32le', '-'], check=True, stdout=open('/tmp/_ph.pcm', 'wb'))
    with open('/tmp/_ph.pcm', 'rb') as f:
        return np.frombuffer(f.read(), dtype=np.float32)


def model():
    import onnxruntime as ort
    fetch()
    sess = ort.InferenceSession(os.path.join(DIR, 'model.onnx'),
                                providers=['CPUExecutionProvider'])
    vocab = json.load(open(os.path.join(DIR, 'vocab.json')))
    return sess, {v: k for k, v in vocab.items()}


_SESS = None


def posteriors(x16):
    global _SESS
    if _SESS is None:
        _SESS = model()
    sess, _ = _SESS
    x = (x16 - x16.mean()) / (x16.std() + 1e-7)
    x = np.concatenate([np.zeros(4000, np.float32), x.astype(np.float32), np.zeros(4000, np.float32)])
    logits = sess.run(None, {sess.get_inputs()[0].name: x[None, :]})[0][0]
    e = np.exp(logits - logits.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)


def heard(post):
    _, inv = model()
    out, prev = [], None
    for i in post.argmax(-1):
        if i != prev and inv[i] not in SPECIAL:
            out.append(inv[i])
        prev = i
    return out


def speech_frames(post):
    blank = post[:, 0]
    keep = post[blank < 0.5]
    return keep if len(keep) else post[[int(blank.argmin())]]


def distance(a, b):
    """DTW over speech frames with -log(p.q) cost; 0 identical, larger less alike."""
    a, b = speech_frames(a), speech_frames(b)
    cost = -np.log(np.clip(a @ b.T, 1e-6, None))
    n, m = cost.shape
    d = np.full((n + 1, m + 1), np.inf)
    d[0, 0] = 0.0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i, j] = cost[i - 1, j - 1] + min(d[i - 1, j], d[i, j - 1], d[i - 1, j - 1])
    return float(d[n, m] / (n + m))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if args[0] == '--score':
        path, target = args[1], args[2]
        x = load_audio(path)
        post = posteriors(x)
        h = heard(post)
        tgt = [c for c in target if c not in '/']
        tpost = posteriors(np.array([], dtype=np.float32))  # placeholder, replaced below
        # build a target posterior by scoring the reference clip for that letter
        ref = os.path.join(REF_DIR, f'{tgt}.wav')
        if os.path.exists(ref):
            rp = posteriors(load_audio(ref))
            print(f'target {target}: reference {os.path.basename(ref)}')
            print(f'heard: {" ".join(h) or "(silence)"}')
            print(f'distance to reference: {distance(post, rp):.4f}')
        else:
            print(f'target {target}: no reference at {ref}')
            print(f'heard: {" ".join(h) or "(silence)"}')
        return

    for p in args:
        x = load_audio(p)
        post = posteriors(x)
        h = heard(post)
        base = os.path.splitext(os.path.basename(p))[0]
        want = TARGET.get(base)
        mark = ''
        if want:
            mark = '  [expect /%s/]' % want
        print(f'{os.path.basename(p):14s} heard: {" ".join(h) or "(silence)"}{mark}', flush=True)


REF_DIR = os.environ.get('SEE_PHONEME_REFS', '/tmp/ols_dl')

if __name__ == '__main__':
    main()
