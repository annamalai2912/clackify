"""
Audio engine — loads sounds, applies pitch variation, plays with pygame
"""
import random
import threading
import numpy as np
from pathlib import Path

try:
    import pygame
    pygame.mixer.pre_init(44100, -16, 1, 256)
    pygame.mixer.init()
    PYGAME_OK = True
except Exception:
    PYGAME_OK = False

_cache: dict[str, "pygame.mixer.Sound"] = {}
_lock = threading.Lock()


def _load(path: Path) -> "pygame.mixer.Sound | None":
    if not PYGAME_OK:
        return None
    key = str(path)
    with _lock:
        if key not in _cache:
            try:
                _cache[key] = pygame.mixer.Sound(str(path))
            except Exception:
                return None
        return _cache[key]


def _pitch_shift(sound: "pygame.mixer.Sound", semitones: float) -> "pygame.mixer.Sound":
    """Crude but effective: resample array to shift pitch."""
    try:
        arr = pygame.sndarray.array(sound)
        factor = 2 ** (semitones / 12.0)
        indices = np.arange(0, len(arr), factor)
        indices = indices[indices < len(arr)].astype(int)
        shifted = arr[indices]
        new_sound = pygame.sndarray.make_sound(shifted.astype(arr.dtype))
        return new_sound
    except Exception:
        return sound


def play(path: Path, volume: float = 0.7, pitch_variation: float = 0.08):
    if not PYGAME_OK or path is None:
        return

    def _play():
        snd = _load(path)
        if snd is None:
            return
        if pitch_variation > 0:
            semitones = random.uniform(-pitch_variation * 12, pitch_variation * 12)
            snd = _pitch_shift(snd, semitones)
        snd.set_volume(max(0.0, min(1.0, volume)))
        snd.play()

    threading.Thread(target=_play, daemon=True).start()


def clear_cache():
    with _lock:
        _cache.clear()


def is_available() -> bool:
    return PYGAME_OK
