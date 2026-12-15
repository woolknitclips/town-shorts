"""Narration voice for Town Shorts: Kokoro (runs locally on CPU, no computer or VoiceStudio needed).
Voice "am_santa" (old man) at speed 1.1, pitched down 1 semitone, with a slight age tremble. The user asked for an
old-man narrator on Dec 15 2026 (before that: af_heart, +2 semitones).

Usage:  python3 voice.py OUTDIR "line one" "line two" ...
Writes OUTDIR/p0.wav, p1.wav, ... (44.1 kHz mono) and prints each line's length.
"""
import os, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(HERE, '..', 'models')
BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
FILES = ['kokoro-v1.0.onnx', 'voices-v1.0.bin']
VOICE = os.environ.get('VOICE', 'am_santa')       # old-man narrator (user request, Dec 15 2026)
SPEED = float(os.environ.get('SPEED', '1.1'))
PITCH = float(os.environ.get('PITCH', '0.944'))     # 0.944 = -1 semitone (a little lower, older)
AGE_FX = os.environ.get('AGE_FX', 'vibrato=f=5.5:d=0.06,aformat=sample_fmts=s16,highpass=f=70,lowpass=f=7500,acompressor=threshold=0.1:ratio=2')


# ------------------------------------------------------------------ say years the way people do (user request)
_ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen ' \
        'seventeen eighteen nineteen'.split()
_TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def _two(n, oh=False):
    if n < 10:
        return ('oh ' if oh else '') + _ONES[n]
    if n < 20:
        return _ONES[n]
    return _TENS[n // 10] + ('-' + _ONES[n % 10] if n % 10 else '')


def say_year(y):
    """1987 -> nineteen eighty-seven, 1905 -> nineteen oh five, 1900 -> nineteen hundred, 2000 -> two thousand,
    2007 -> two thousand seven, 2026 -> twenty twenty-six."""
    hi, lo = divmod(y, 100)
    if 2000 <= y <= 2009:
        return 'two thousand' + (' ' + _ONES[lo] if lo else '')
    if lo == 0:
        return _two(hi) + ' hundred'
    return _two(hi) + ' ' + _two(lo, oh=True)


def _plural_tens(n):
    w = _two(n)
    return w[:-1] + 'ies' if w.endswith('y') else w + 's'


def speakable(text):
    """rewrite years and decades for the TTS only (captions keep the digits)."""
    import re
    text = re.sub(r"\b(1[1-9]|20)(\d0)'?s\b", lambda m: say_year(int(m.group(1)) * 100)[:-7].strip() + ' ' +
                  _plural_tens(int(m.group(2))) if int(m.group(2)) else say_year(int(m.group(1) + m.group(2))) + 's', text)
    text = re.sub(r"(?<![\w$])'?([1-9])0s\b", lambda m: _plural_tens(int(m.group(1)) * 10), text)
    text = re.sub(r"\b(?<![\d$.,])(1\d\d\d|2[01]\d\d)(?![\d,.]\d)\b", lambda m: say_year(int(m.group(1))), text)
    return text


def ensure_model():
    os.makedirs(MODEL_DIR, exist_ok=True)
    for f in FILES:
        p = os.path.join(MODEL_DIR, f)
        if not os.path.exists(p) or os.path.getsize(p) < 1_000_000:
            subprocess.run(['curl', '-sL', '--max-time', '600', '-o', p, BASE + f], check=True)
    return [os.path.join(MODEL_DIR, f) for f in FILES]


def speak(lines, outdir):
    from kokoro_onnx import Kokoro
    import soundfile as sf
    m, v = ensure_model()
    k = Kokoro(m, v)
    os.makedirs(outdir, exist_ok=True)
    for i, line in enumerate(lines):
        s, sr = k.create(speakable(line), voice=VOICE, speed=SPEED, lang='en-us')
        raw = os.path.join(outdir, f'raw{i}.wav')
        sf.write(raw, s, sr)
        out = os.path.join(outdir, f'p{i}.wav')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', raw, '-af',
                        f'asetrate={int(sr * PITCH)},aresample=44100' + (',' + AGE_FX if AGE_FX else ''), '-ac', '1', out],
                       check=True)
        os.remove(raw)
        print(i, round(len(s) / sr / PITCH, 2), line)


if __name__ == '__main__':
    speak(sys.argv[2:], sys.argv[1])
