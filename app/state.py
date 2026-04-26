"""
AppState — single source of truth, persisted to config.json
"""
import json
import os
from pathlib import Path

CONFIG_PATH = Path.home() / ".clackify" / "config.json"
PACKS_PATH  = Path.home() / ".clackify" / "packs"
CREDITS_PATH = Path.home() / ".clackify" / "credits.json"

DEFAULT_CONFIG = {
    "active_pack": "default",
    "volume": 0.7,
    "pitch_variation": 0.08,
    "enabled": True,
    "start_on_boot": False,
    "mute_on_call": True,
    "freesound_api_key": "",
    "key_sounds": {
        "default": None,
        "space":   None,
        "enter":   None,
        "backspace": None,
    },
}


class AppState:
    def __init__(self):
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        PACKS_PATH.mkdir(parents=True, exist_ok=True)

        self._data = dict(DEFAULT_CONFIG)
        self._load()
        self._callbacks = []

    # ── persistence ──────────────────────────────────────────────────────────

    def _load(self):
        if CONFIG_PATH.exists():
            try:
                saved = json.loads(CONFIG_PATH.read_text())
                self._data.update(saved)
            except Exception:
                pass

    def save(self):
        CONFIG_PATH.write_text(json.dumps(self._data, indent=2))

    # ── properties ───────────────────────────────────────────────────────────

    @property
    def enabled(self) -> bool:
        return self._data["enabled"]

    @enabled.setter
    def enabled(self, v: bool):
        self._data["enabled"] = v
        self._notify()
        self.save()

    @property
    def volume(self) -> float:
        return self._data["volume"]

    @volume.setter
    def volume(self, v: float):
        self._data["volume"] = round(v, 2)
        self._notify()
        self.save()

    @property
    def pitch_variation(self) -> float:
        return self._data["pitch_variation"]

    @pitch_variation.setter
    def pitch_variation(self, v: float):
        self._data["pitch_variation"] = round(v, 3)
        self.save()

    @property
    def active_pack(self) -> str:
        return self._data["active_pack"]

    @active_pack.setter
    def active_pack(self, v: str):
        self._data["active_pack"] = v
        self._notify()
        self.save()

    @property
    def key_sounds(self) -> dict:
        return self._data["key_sounds"]

    def set_key_sound(self, key: str, path: str | None):
        self._data["key_sounds"][key] = path
        self._notify()
        self.save()

    @property
    def start_on_boot(self) -> bool:
        return self._data["start_on_boot"]

    @start_on_boot.setter
    def start_on_boot(self, v: bool):
        self._data["start_on_boot"] = v
        self.save()

    @property
    def mute_on_call(self) -> bool:
        return self._data.get("mute_on_call", True)

    @mute_on_call.setter
    def mute_on_call(self, v: bool):
        self._data["mute_on_call"] = v
        self.save()

    @property
    def freesound_api_key(self) -> str:
        return self._data.get("freesound_api_key", "")

    @freesound_api_key.setter
    def freesound_api_key(self, v: str):
        self._data["freesound_api_key"] = v.strip()
        self.save()

    # ── credits ──────────────────────────────────────────────────────────────

    def save_credit(self, sound_id: str, info: dict):
        credits = {}
        if CREDITS_PATH.exists():
            try:
                credits = json.loads(CREDITS_PATH.read_text())
            except Exception:
                pass
        credits[sound_id] = info
        CREDITS_PATH.write_text(json.dumps(credits, indent=2))

    def get_credits(self) -> dict:
        if CREDITS_PATH.exists():
            try:
                return json.loads(CREDITS_PATH.read_text())
            except Exception:
                pass
        return {}

    # ── observers ────────────────────────────────────────────────────────────

    def subscribe(self, cb):
        self._callbacks.append(cb)

    def _notify(self):
        for cb in self._callbacks:
            try:
                cb()
            except Exception:
                pass

    # ── pack helpers ─────────────────────────────────────────────────────────

    def get_pack_dir(self, pack_name: str) -> Path:
        if pack_name == "default":
            return Path(__file__).parent.parent / "sfx" / "default"
        return PACKS_PATH / pack_name

    def list_packs(self) -> list[str]:
        packs = ["default"]
        if PACKS_PATH.exists():
            for p in PACKS_PATH.iterdir():
                if p.is_dir():
                    packs.append(p.name)
        return packs

    def get_sound_for_key(self, key_name: str) -> Path | None:
        """Return resolved sound path for a key event."""
        # 1. Check explicit overrides (Key Mapping)
        custom = self.key_sounds.get(key_name)
        if custom and Path(custom).exists():
            return Path(custom)

        # 2. Try the active pack
        sound = self._find_in_pack(self.active_pack, key_name)
        if sound:
            return sound

        # 3. Fallback to default pack
        if self.active_pack != "default":
            return self._find_in_pack("default", key_name)

        return None

    def _find_in_pack(self, pack_name: str, key_name: str) -> Path | None:
        """Helper to find a sound file in a specific pack directory."""
        pack_dir = self.get_pack_dir(pack_name)
        candidates = {
            "space": ["space.wav", "space.ogg", "space.mp3"],
            "enter": ["enter.wav", "enter.ogg", "enter.mp3"],
            "backspace": ["backspace.wav", "backspace.ogg", "backspace.mp3"],
        }
        if key_name in candidates:
            for fname in candidates[key_name]:
                p = pack_dir / fname
                if p.exists():
                    return p

        # Generic click fallbacks
        for fname in ["click.wav", "click.ogg", "click.mp3", "key.wav"]:
            p = pack_dir / fname
            if p.exists():
                return p
        return None
