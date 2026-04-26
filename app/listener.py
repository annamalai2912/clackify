"""
KeyListener — global keyboard hook via pynput
"""
from pynput import keyboard as kb
from app import audio
from app.state import AppState


_SPECIAL_MAP = {
    kb.Key.space:     "space",
    kb.Key.enter:     "enter",
    kb.Key.backspace: "backspace",
}


class KeyListener:
    def __init__(self, state: AppState):
        self.state = state
        self._listener = None
        self._stats = {"total": 0, "session": 0}

    # ── public ───────────────────────────────────────────────────────────────

    def start(self):
        with kb.Listener(on_press=self._on_press) as listener:
            self._listener = listener
            listener.join()

    def stop(self):
        if self._listener:
            self._listener.stop()

    @property
    def stats(self) -> dict:
        return dict(self._stats)

    # ── private ──────────────────────────────────────────────────────────────

    def _on_press(self, key):
        if not self.state.enabled:
            return

        key_name = _SPECIAL_MAP.get(key, "default")
        sound_path = self.state.get_sound_for_key(key_name)

        if sound_path:
            audio.play(
                sound_path,
                volume=self.state.volume,
                pitch_variation=self.state.pitch_variation,
            )

        self._stats["total"] += 1
        self._stats["session"] += 1
