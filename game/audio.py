"""Music and sound effects, with synthesized chiptune placeholders.

Replace a placeholder by adding a file (assets_local/ is checked before assets/):
  bgm/<name>.ogg | .wav | .mp3   looping music
  sfx/<name>.wav | .ogg          one-shot sound
Placeholders are generated in memory, so no audio files are needed to run.
"""
import array
import random
import threading
import wave

import pygame

from .assets import find
from .settings import MUSIC_VOLUME, ROOT, SFX_VOLUME

CACHE = ROOT / ".cache" / "audio"

missing = {}
_ok = False
_rate = 22050
_chans = 1
_sfx = {}
_music_name = None
_music_ch = None
_muted = False

# --- tiny synthesizer -----------------------------------------------------

NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(note):
    """'A4' -> 440.0"""
    name, octave = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)


def _square(f, t, duty=0.5):
    return 1.0 if (f * t) % 1.0 < duty else -1.0


def _tri(f, t):
    p = (f * t) % 1.0
    return 4 * p - 1 if p < 0.5 else 3 - 4 * p


def _render(voices, seconds):
    """voices: list of (wave, [(start_s, dur_s, freq, vol)]). Returns a Sound."""
    return pygame.mixer.Sound(buffer=_pcm(voices, seconds))


def _pcm(voices, seconds):
    """Raw int16 PCM bytes in the mixer's format. Safe to call from a worker thread."""
    n = int(seconds * _rate)
    buf = [0.0] * n
    for kind, notes in voices:
        for start, dur, f, vol in notes:
            a, b = int(start * _rate), min(n, int((start + dur) * _rate))
            ln = max(1, b - a)
            for i in range(a, b):
                t = i / _rate
                env = min(1.0, (i - a) / 80) * (1 - (i - a) / ln) ** 0.6  # click-free attack, decay
                if kind == "noise":
                    s = random.uniform(-1, 1)
                elif kind == "tri":
                    s = _tri(f, t)
                else:
                    s = _square(f, t, kind)
                buf[i] += s * vol * env
    out = array.array("h", (int(max(-1, min(1, v)) * 30000) for v in buf))
    if _chans == 2:
        st = array.array("h", [0]) * (2 * len(out))
        st[0::2] = out
        st[1::2] = out
        out = st
    return out.tobytes()


SFX_RECIPES = {
    "blip":    lambda: [(0.5, [(0, 0.035, 660, 0.25)])],
    "select":  lambda: [(0.25, [(0, 0.04, 880, 0.3), (0.04, 0.05, 1320, 0.3)])],
    "move":    lambda: [(0.5, [(0, 0.03, 520, 0.2)])],
    "cancel":  lambda: [(0.5, [(0, 0.05, 440, 0.3), (0.05, 0.06, 330, 0.3)])],
    "stamp":   lambda: [("noise", [(0, 0.09, 0, 0.6)]), ("tri", [(0, 0.15, 70, 0.9)])],
    "reveal":  lambda: [(0.25, [(i * 0.05, 0.06, hz(n), 0.3) for i, n in enumerate(["C5", "E5", "G5", "C6"])])],
    "slide":   lambda: [("noise", [(0, 0.18, 0, 0.18)])],
    "buzz":    lambda: [(0.5, [(i * 0.12, 0.08, 110, 0.35) for i in range(3)])],
    "door":    lambda: [("noise", [(0, 0.06, 0, 0.4)]), ("tri", [(0.02, 0.1, 110, 0.6)])],
    "bell":    lambda: [(0.25, [(0, 0.35, hz("E6"), 0.25), (0.1, 0.35, hz("B5"), 0.2)])],
    "fanfare": lambda: [(0.5, [(i * 0.1, 0.12 if i < 3 else 0.4, hz(n), 0.3) for i, n in enumerate(["C5", "E5", "G5", "C6"])])],
}

# Each track: tempo, bars of (chord root, quality) and a lead pattern of scale steps (None = rest).
SONGS = {
    "title":  (84, [("A3", "m"), ("F3", "M"), ("C3", "M"), ("G3", "M")], [0, 2, 4, None, 7, 4, 2, None]),
    "school": (112, [("C3", "M"), ("A3", "m"), ("F3", "M"), ("G3", "M")], [0, 4, 7, 4, 2, 4, 9, 7]),
    "shady":  (96, [("D3", "m"), ("D3", "m"), ("A#2", "M"), ("A2", "M")], [0, None, 3, 5, None, 3, 2, None]),
    "day":    (126, [("G3", "M"), ("E3", "m"), ("C3", "M"), ("D3", "M")], [0, 2, 4, 2, 7, 4, 2, 4]),
    "night":  (76, [("E3", "m"), ("C3", "M"), ("G3", "M"), ("D3", "M")], [4, None, 2, None, 0, None, None, 2]),
    "report": (100, [("F3", "M"), ("G3", "M"), ("E3", "m"), ("A3", "m")], [0, 4, 7, 9, 7, 4, 2, None]),
}
STEPS = {"M": [0, 2, 4, 5, 7, 9, 11, 12, 14, 16], "m": [0, 2, 3, 5, 7, 8, 10, 12, 14, 15]}


def _song_pcm(name):
    tempo, bars, pattern = SONGS.get(name, SONGS["title"])
    beat = 60 / tempo / 2  # eighth notes
    lead, bass, arp = [], [], []
    t = 0.0
    for rep in range(2):
        for root, q in bars:
            base = hz(root)
            for k, step in enumerate(pattern):
                if step is not None:
                    st = STEPS[q][step % len(STEPS[q])] + (12 if rep == 1 and k % 4 == 3 else 0)
                    lead.append((t + k * beat, beat * 0.9, base * 4 * 2 ** (st / 12), 0.16))
                arp.append((t + k * beat, beat * 0.5, base * 2 * 2 ** (STEPS[q][(k * 2) % 5] / 12), 0.05))
            for k in range(4):
                bass.append((t + k * 2 * beat, beat * 1.8, base, 0.35))
            t += len(pattern) * beat
    return _pcm([(0.25, lead), (0.5, arp), ("tri", bass)], t)


# Placeholder songs take ~1.5 s each to synthesize, so they are made in a
# background thread at start-up and cached as WAV files in .cache/audio/.
_song_bytes = {}
_want = None


def _cache_path(name):
    return CACHE / f"{name}_{_rate}_{_chans}.wav"


def _prepare_songs():
    order = ["title"] + [n for n in SONGS if n != "title"]
    for name in order:
        path = _cache_path(name)
        if path.exists():
            continue
        data = _song_pcm(name)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            with wave.open(str(tmp), "wb") as w:
                w.setnchannels(_chans)
                w.setsampwidth(2)
                w.setframerate(_rate)
                w.writeframes(data)
            tmp.replace(path)  # atomic: a cache file that exists is always complete
        except OSError:
            pass
        _song_bytes[name] = data


# --- public API ---------------------------------------------------------------

def init():
    global _ok, _rate, _chans, _music_ch
    try:
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.mixer.init()
        _rate, _, _chans = pygame.mixer.get_init()
        pygame.mixer.set_reserved(1)
        _music_ch = pygame.mixer.Channel(0)
        _ok = True
        threading.Thread(target=_prepare_songs, daemon=True).start()
    except pygame.error:
        _ok = False


def toggle_mute():
    global _muted
    _muted = not _muted
    if _ok:
        pygame.mixer.music.set_volume(0 if _muted else MUSIC_VOLUME)
        _music_ch.set_volume(0 if _muted else MUSIC_VOLUME)
    return _muted


def _file(folder, name):
    for ext in (".ogg", ".wav", ".mp3"):
        p = find(f"{folder}/{name}{ext}")
        if p:
            return p
    return None


def sfx(name, volume=1.0):
    if not _ok or _muted:
        return
    if name not in _sfx:
        p = _file("sfx", name)
        if p:
            _sfx[name] = pygame.mixer.Sound(str(p))
        else:
            missing[f"assets/sfx/{name}.wav"] = "short sound effect"
            _sfx[name] = _render(SFX_RECIPES.get(name, SFX_RECIPES["blip"])(), 0.5)
    snd = _sfx[name]
    snd.set_volume(SFX_VOLUME * volume)
    snd.play()


def blip(pitch=1.0):
    """Text-typing blip; pitch gives each speaker a voice."""
    if not _ok or _muted:
        return
    key = f"_blip{pitch:.2f}"
    if key not in _sfx:
        p = _file("sfx", "blip")
        _sfx[key] = pygame.mixer.Sound(str(p)) if p else _render([(0.5, [(0, 0.035, 520 * pitch, 0.22)])], 0.05)
        if not p:
            missing["assets/sfx/blip.wav"] = "text blip (pitch is varied per speaker)"
    _sfx[key].set_volume(SFX_VOLUME * 0.6)
    _sfx[key].play()


def music(name):
    """Start looping a track; does nothing if it is already playing."""
    global _music_name, _want
    if not _ok or name == _music_name:
        return
    _music_name = name
    _want = None
    pygame.mixer.music.stop()
    _music_ch.stop()
    if not name:
        return
    p = _file("bgm", name)
    vol = 0 if _muted else MUSIC_VOLUME
    if p:
        pygame.mixer.music.load(str(p))
        pygame.mixer.music.set_volume(vol)
        pygame.mixer.music.play(-1)
    else:
        missing[f"assets/bgm/{name}.ogg"] = "looping music"
        _want = name
        update()


def update():
    """Called every frame: starts a placeholder song once it is ready."""
    global _want
    if not _want:
        return
    key = f"_song_{_want}"
    if key not in _sfx:
        if _want in _song_bytes:
            _sfx[key] = pygame.mixer.Sound(buffer=_song_bytes[_want])
        elif _cache_path(_want).exists():
            _sfx[key] = pygame.mixer.Sound(str(_cache_path(_want)))
        else:
            return
    _music_ch.set_volume(0 if _muted else MUSIC_VOLUME)
    _music_ch.play(_sfx[key], loops=-1)
    _want = None
