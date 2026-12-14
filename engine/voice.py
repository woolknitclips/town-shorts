"""Narration voice for Town Shorts: Kokoro (runs locally on CPU, no computer or VoiceStudio needed).
Voice "af_heart" at speed 1.15, then pitched up 2 semitones. This is the voice the user chose ("Voice sample A").

Usage:  python3 voice.py OUTDIR "line one" "line two" ...
Writes OUTDIR/p0.wav, p1.wav, ... (44.1 kHz mono) and prints each line's length.
"""
import os, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(HERE, '..', 'models')
BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
FILES = ['kokoro-v1.0.onnx', 'voices-v1.0.bin']
VOICE, SPEED, PITCH = 'af_heart', 1.15, 1.122   # 1.122 = +2 semitones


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
        s, sr = k.create(line, voice=VOICE, speed=SPEED, lang='en-us')
        raw = os.path.join(outdir, f'raw{i}.wav')
        sf.write(raw, s, sr)
        out = os.path.join(outdir, f'p{i}.wav')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', raw, '-af',
                        f'asetrate={int(sr * PITCH)},aresample=44100', '-ac', '1', out], check=True)
        os.remove(raw)
        print(i, round(len(s) / sr / PITCH, 2), line)


if __name__ == '__main__':
    speak(sys.argv[2:], sys.argv[1])
