"""
System tray icon via pystray
"""
import threading
from app.state import AppState
from app.listener import KeyListener

try:
    import pystray
    from PIL import Image, ImageDraw
    TRAY_OK = True
except ImportError:
    TRAY_OK = False


def _make_icon(enabled: bool = True) -> "Image.Image":
    try:
        from pathlib import Path
        icon_path = Path(__file__).parent.parent / "key.png"
        if not icon_path.exists():
            # Fallback to drawn icon if key.png is missing
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            color = "#1D9E75" if enabled else "#888780"
            d.rounded_rectangle([4, 16, 60, 48], radius=6, fill=color)
            return img
            
        img_source = Image.open(icon_path).convert("RGBA")
        
        # Resize maintaining aspect ratio
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        temp = img_source.copy()
        temp.thumbnail((64, 64), Image.Resampling.LANCZOS)
        ofs_x = (64 - temp.width) // 2
        ofs_y = (64 - temp.height) // 2
        img.paste(temp, (ofs_x, ofs_y), temp)
        
        if not enabled:
            # Grayscale / desaturate if disabled
            alpha = img.getchannel('A')
            img = img.convert("L").convert("RGBA")
            img.putalpha(alpha)
            # Optional: dim it a bit
            enhancer = Image.new("RGBA", img.size, (0, 0, 0, 100))
            img = Image.alpha_composite(img, enhancer)
            
        return img
    except Exception:
        # Final fallback
        return Image.new("RGBA", (64, 64), (29, 158, 117, 255))


class ClackifyTray:
    def __init__(self, state: AppState, listener: KeyListener):
        self.state = state
        self.listener = listener
        self._icon = None
        self._gui_thread = None
        state.subscribe(self._refresh_icon)

    def run(self):
        if not TRAY_OK:
            # Fallback: just open GUI directly
            self._open_gui()
            return

        menu = pystray.Menu(
            pystray.MenuItem("Open Clackify", self._open_gui, default=True),
            pystray.MenuItem("Enabled", self._toggle, checked=lambda _: self.state.enabled),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self._quit),
        )
        self._icon = pystray.Icon(
            "clackify",
            _make_icon(self.state.enabled),
            "Clackify",
            menu=menu,
        )
        self._icon.run()

    def _toggle(self, icon=None, item=None):
        self.state.enabled = not self.state.enabled
        self._refresh_icon()

    def _refresh_icon(self):
        if self._icon:
            try:
                self._icon.icon = _make_icon(self.state.enabled)
            except Exception:
                pass

    def _open_gui(self, icon=None, item=None):
        if self._gui_thread and self._gui_thread.is_alive():
            return
        self._gui_thread = threading.Thread(target=self._launch_gui, daemon=False)
        self._gui_thread.start()

    def _launch_gui(self):
        from app.gui import ClackifyApp
        app = ClackifyApp(self.state, self.listener)
        app.run()

    def _quit(self, icon=None, item=None):
        self.listener.stop()
        if self._icon:
            self._icon.stop()
