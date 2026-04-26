"""
Clackify GUI — CustomTkinter
Tabs: Dashboard · Sound Hub · My Packs · Key Mapping · Settings
"""
import threading
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

import customtkinter as ctk
from app.state import AppState, PACKS_PATH
from app.listener import KeyListener
from app.freesound import FreesoundClient

# ── theme ──────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

GREEN  = "#22C55E"
GREEN2 = "#16A34A"
MUTED  = "#94A3B8"
BG     = "#0F172A"
CARD   = "#1E293B"
BORDER = "#334155"
SIDEBAR_BG = "#0B1120" # Darker than main content for depth
TEXT   = "#F8FAFC"
DIM    = "#94A3B8"
GLASS  = "#FFFFFF0D" # Not directly usable in CTK, but good for reference

FONT_HEAD  = ("DM Sans", 20, "bold")
FONT_SUB   = ("DM Sans", 13)
FONT_BODY  = ("DM Sans", 12)
FONT_SMALL = ("DM Sans", 11)
FONT_MONO  = ("JetBrains Mono", 11)


# ── helpers ────────────────────────────────────────────────────────────────

def card_frame(parent, **kw) -> ctk.CTkFrame:
    return ctk.CTkFrame(
        parent,
        fg_color=CARD,
        corner_radius=12,
        border_width=1,
        border_color=BORDER,
        **kw,
    )


def label(parent, text, font=FONT_BODY, color=TEXT, **kw) -> ctk.CTkLabel:
    return ctk.CTkLabel(parent, text=text, font=font, text_color=color, **kw)


def muted_label(parent, text, **kw) -> ctk.CTkLabel:
    return label(parent, text, color=DIM, font=FONT_SMALL, **kw)


# ══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD TAB
# ══════════════════════════════════════════════════════════════════════════════

class DashboardTab(ctk.CTkFrame):
    def __init__(self, parent, state: AppState, listener: KeyListener):
        super().__init__(parent, fg_color="transparent")
        self.state = state
        self.listener = listener
        self._build()
        self.state.subscribe(self._refresh)
        self._tick()

    def _build(self):
        # Hero toggle
        hero = card_frame(self)
        hero.pack(fill="x", padx=20, pady=(20, 10))

        left = ctk.CTkFrame(hero, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=20, pady=16)

        label(left, "Clackify", font=("DM Sans", 22, "bold")).pack(anchor="w")
        self._status_lbl = muted_label(left, "Active — listening to all keys")
        self._status_lbl.pack(anchor="w", pady=(2, 0))

        self._toggle_btn = ctk.CTkButton(
            hero, text="ON", width=70, height=36,
            fg_color=GREEN, hover_color=GREEN2,
            font=("DM Sans", 13, "bold"),
            corner_radius=8,
            command=self._toggle,
        )
        self._toggle_btn.pack(side="right", padx=20, pady=16)

        # Stats row
        stats_row = ctk.CTkFrame(self, fg_color="transparent")
        stats_row.pack(fill="x", padx=20, pady=6)
        stats_row.columnconfigure((0, 1, 2), weight=1)

        self._stat_session = self._stat_card(stats_row, "0", "Keys this session", 0)
        self._stat_total   = self._stat_card(stats_row, "0", "Total keys typed", 1)
        self._stat_wpm     = self._stat_card(stats_row, "—", "Live WPM", 2)

        # Volume
        vol_card = card_frame(self)
        vol_card.pack(fill="x", padx=20, pady=6)
        vol_inner = ctk.CTkFrame(vol_card, fg_color="transparent")
        vol_inner.pack(fill="x", padx=16, pady=14)

        row = ctk.CTkFrame(vol_inner, fg_color="transparent")
        row.pack(fill="x")
        label(row, "Master volume").pack(side="left")
        self._vol_val = label(row, f"{int(self.state.volume*100)}%", color=GREEN)
        self._vol_val.pack(side="right")

        self._vol_slider = ctk.CTkSlider(
            vol_inner, from_=0, to=1,
            number_of_steps=20,
            progress_color=GREEN, button_color=GREEN, button_hover_color=GREEN2,
            command=self._vol_changed,
        )
        self._vol_slider.set(self.state.volume)
        self._vol_slider.pack(fill="x", pady=(8, 0))

        # Active pack
        pack_card = card_frame(self)
        pack_card.pack(fill="x", padx=20, pady=6)
        prow = ctk.CTkFrame(pack_card, fg_color="transparent")
        prow.pack(fill="x", padx=16, pady=14)
        label(prow, "Active sound pack").pack(side="left")
        self._pack_lbl = label(prow, self.state.active_pack.title(), color=GREEN)
        self._pack_lbl.pack(side="right")

    def _stat_card(self, parent, value, label_text, col):
        f = card_frame(parent)
        f.grid(row=0, column=col, padx=4, pady=0, sticky="ew")
        val_lbl = label(f, value, font=("DM Sans", 24, "bold"), color=GREEN)
        val_lbl.pack(pady=(14, 2))
        muted_label(f, label_text).pack(pady=(0, 14))
        return val_lbl

    def _toggle(self):
        self.state.enabled = not self.state.enabled
        self._refresh()

    def _vol_changed(self, v):
        self.state.volume = v
        self._vol_val.configure(text=f"{int(v*100)}%")

    def _refresh(self):
        on = self.state.enabled
        self._toggle_btn.configure(text="ON" if on else "OFF",
                                   fg_color=GREEN if on else "#3A3A3A")
        self._status_lbl.configure(
            text="Active — listening to all keys" if on else "Paused — press ON to resume"
        )
        self._pack_lbl.configure(text=self.state.active_pack.title())

    def _tick(self):
        stats = self.listener.stats
        self._stat_session.configure(text=f"{stats['session']:,}")
        self._stat_total.configure(text=f"{stats['total']:,}")
        self.after(1000, self._tick)


# ══════════════════════════════════════════════════════════════════════════════
#  SOUND HUB TAB
# ══════════════════════════════════════════════════════════════════════════════

class SoundHubTab(ctk.CTkFrame):
    def __init__(self, parent, state: AppState):
        super().__init__(parent, fg_color="transparent")
        self.state = state
        self.client = FreesoundClient()
        self._results: list[dict] = []
        self._downloaded: set[str] = set()
        self._build()

    def _build(self):
        # API key bar
        key_card = card_frame(self)
        key_card.pack(fill="x", padx=20, pady=(20, 8))
        kr = ctk.CTkFrame(key_card, fg_color="transparent")
        kr.pack(fill="x", padx=14, pady=12)

        label(kr, "Freesound API key").pack(side="left")
        ctk.CTkButton(
            kr, text="Get free key ↗", width=110, height=28,
            fg_color="transparent", border_width=1, border_color=BORDER,
            font=FONT_SMALL, text_color=DIM,
            command=lambda: __import__("webbrowser").open("https://freesound.org/apiv2/apply/"),
        ).pack(side="right", padx=(8, 0))

        self._key_entry = ctk.CTkEntry(
            kr, placeholder_text="Paste your API key here…",
            height=30, font=FONT_MONO,
            fg_color=BG, border_color=BORDER,
            show="*",
        )
        if self.state.freesound_api_key:
            self._key_entry.insert(0, self.state.freesound_api_key)
        self._key_entry.pack(side="right", expand=True, fill="x", padx=(10, 8))

        # Search bar
        search_card = card_frame(self)
        search_card.pack(fill="x", padx=20, pady=4)
        sr = ctk.CTkFrame(search_card, fg_color="transparent")
        sr.pack(fill="x", padx=14, pady=12)

        self._search_entry = ctk.CTkEntry(
            sr, placeholder_text="Search sounds… e.g. mechanical keyboard, typewriter, clicky",
            height=34, font=FONT_BODY,
            fg_color=BG, border_color=BORDER,
        )
        self._search_entry.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self._search_entry.bind("<Return>", lambda e: self._do_search())

        ctk.CTkButton(
            sr, text="Search", width=80, height=34,
            fg_color=GREEN, hover_color=GREEN2,
            font=("DM Sans", 12, "bold"),
            command=self._do_search,
        ).pack(side="right")

        # Quick tags
        tags_row = ctk.CTkFrame(self, fg_color="transparent")
        tags_row.pack(fill="x", padx=20, pady=(0, 8))
        for tag in ["mechanical keyboard", "typewriter", "cherry mx", "thock", "bubble switch", "clicky"]:
            ctk.CTkButton(
                tags_row, text=tag, height=24,
                fg_color=CARD, hover_color=BORDER,
                border_width=1, border_color=BORDER,
                font=FONT_SMALL, text_color=DIM,
                corner_radius=20,
                command=lambda t=tag: self._quick_search(t),
            ).pack(side="left", padx=(0, 6))

        # Status / results area
        self._status_lbl = muted_label(self, "Enter your API key and search for sounds")
        self._status_lbl.pack(pady=6, padx=20, anchor="w")

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=20, pady=(0, 12))
        
        # Container for results to avoid destroying scrollbar/canvas
        self._results_frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
        self._results_frame.pack(fill="both", expand=True)
        self._results_frame.columnconfigure((0, 1), weight=1, pad=10)

        # CC notice
        notice = ctk.CTkFrame(self, fg_color="#0A1F18", corner_radius=8)
        notice.pack(fill="x", padx=20, pady=(0, 16))
        muted_label(
            notice,
            "All results are Creative Commons licensed. Attribution is auto-saved to credits.json when you download.",
        ).pack(padx=12, pady=8)

    def _quick_search(self, tag: str):
        self._search_entry.delete(0, "end")
        self._search_entry.insert(0, tag)
        self._do_search()

    def _do_search(self):
        key = self._key_entry.get().strip()
        if not key:
            messagebox.showwarning("API Key", "Please enter your Freesound API key first.\nGet one free at freesound.org/apiv2/apply/")
            return
        
        # Save key if new
        if key != self.state.freesound_api_key:
            self.state.freesound_api_key = key

        self.client.set_key(key)
        query = self._search_entry.get().strip()
        if not query:
            return
        self._status_lbl.configure(text=f"Searching for '{query}'…")
        self._clear_results()
        self.client.search(
            query,
            callback=self._on_results,
            error_cb=self._on_error,
        )

    def _on_results(self, results: list):
        self._results = results
        self.after(0, self._render_results)

    def _on_error(self, msg: str):
        self.after(0, lambda: self._status_lbl.configure(text=f"Error: {msg}"))

    def _render_results(self):
        self._clear_results()
        count = len(self._results)
        self._status_lbl.configure(text=f"{count} results found")
        
        # Render in batches to avoid freezing
        self._render_batch(0)

    def _render_batch(self, start_idx: int):
        batch_size = 6
        end_idx = min(start_idx + batch_size, len(self._results))
        
        for i in range(start_idx, end_idx):
            self._add_result_card(self._results[i], i)
            
        if end_idx < len(self._results):
            self.after(10, lambda: self._render_batch(end_idx))

    def _clear_results(self):
        # Only destroy children of the results frame
        for w in self._results_frame.winfo_children():
            w.destroy()

    def _add_result_card(self, sound: dict, index: int):
        row = index // 2
        col = index % 2
        
        card = card_frame(self._results_frame)
        card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=14, pady=14)

        # Title (truncated)
        name = sound["name"][:35] + ("..." if len(sound["name"]) > 35 else "")
        label(inner, name, font=("DM Sans", 12, "bold"), wraplength=200).pack(anchor="w")
        
        meta = f"by {sound['author']}"
        muted_label(inner, meta).pack(anchor="w", pady=(2, 0))
        
        meta2 = f"{sound['duration']}s  ·  {sound['license_short']}"
        muted_label(inner, meta2).pack(anchor="w", pady=(0, 8))

        # Buttons Row
        btn_row = ctk.CTkFrame(inner, fg_color="transparent")
        btn_row.pack(fill="x", pady=(8, 0))

        if sound["preview_url"]:
            ctk.CTkButton(
                btn_row, text="▶", width=34, height=30,
                fg_color="transparent", border_width=1, border_color=BORDER,
                font=FONT_SMALL, text_color=DIM,
                command=lambda s=sound: self._preview(s),
            ).pack(side="left", padx=(0, 6))

        sid = sound["id"]
        v_var = ctk.StringVar(value="✓ Added" if sid in self._downloaded else "Assign to...")
        assign_menu = ctk.CTkOptionMenu(
            btn_row,
            values=["Assign to...", "Default Click", "Spacebar", "Enter", "Backspace", "Just Add to Pack"],
            variable=v_var,
            width=140, height=30,
            fg_color=BORDER,
            button_color=GREEN, button_hover_color=GREEN2,
            dropdown_fg_color=CARD,
            font=FONT_SMALL,
            command=lambda v, s=sound, var=v_var: self._download_and_assign(s, v, var),
        )
        assign_menu.pack(side="left", expand=True, fill="x")

    def _preview(self, sound: dict):
        import urllib.request, io
        try:
            import pygame
            req = urllib.request.Request(
                sound["preview_url"], headers={"User-Agent": "Clackify/1.0"}
            )
            data = urllib.request.urlopen(req, timeout=8).read()
            buf = io.BytesIO(data)
            pygame.mixer.music.load(buf, "mp3")
            pygame.mixer.music.play()
        except Exception as e:
            messagebox.showerror("Preview", f"Could not play preview:\n{e}")

    def _download_and_assign(self, sound: dict, choice: str, var: ctk.StringVar):
        if choice == "Assign to..." or choice == "✓ Added":
            return

        key_map = {
            "Default Click": "default",
            "Spacebar": "space",
            "Enter": "enter",
            "Backspace": "backspace"
        }
        target_key = key_map.get(choice) # None if "Just Add to Pack"

        pack_name = self.state.active_pack
        if pack_name == "default":
            pack_name = "my_sounds"
            self.state.active_pack = pack_name

        self.client.download_to_pack(
            sound, pack_name, self.state,
            done_cb=lambda path: self.after(0, lambda: self._on_downloaded(sound["id"], path, target_key, var)),
            error_cb=lambda e: self.after(0, lambda: self._on_dl_error(e, var)),
        )

    def _on_downloaded(self, sid: str, path: str, target_key: str | None, var: ctk.StringVar):
        self._downloaded.add(sid)
        var.set("✓ Added")
        
        if target_key:
            self.state.set_key_sound(target_key, path)
            messagebox.showinfo("Sound Hub", f"Assigned to {target_key}:\n{Path(path).name}")
        else:
            messagebox.showinfo("Sound Hub", f"Added to pack:\n{Path(path).name}")

    def _on_dl_error(self, msg: str, var: ctk.StringVar):
        var.set("Assign to...")
        messagebox.showerror("Download", f"Download failed:\n{msg}")


# ══════════════════════════════════════════════════════════════════════════════
#  MY PACKS TAB
# ══════════════════════════════════════════════════════════════════════════════

class MyPacksTab(ctk.CTkFrame):
    def __init__(self, parent, state: AppState):
        super().__init__(parent, fg_color="transparent")
        self.state = state
        self._build()
        self.state.subscribe(self._render_files)

    def _build(self):
        # Upload zone
        upload_card = card_frame(self)
        upload_card.pack(fill="x", padx=20, pady=(20, 10))
        u = ctk.CTkFrame(upload_card, fg_color="transparent")
        u.pack(fill="x", padx=20, pady=20)

        label(u, "Import your own sounds", font=("DM Sans", 14, "bold")).pack(anchor="w")
        muted_label(u, "WAV, MP3, OGG, FLAC — your files stay local, never uploaded anywhere").pack(anchor="w", pady=(3, 12))

        btn_row = ctk.CTkFrame(u, fg_color="transparent")
        btn_row.pack(anchor="w")

        ctk.CTkButton(
            btn_row, text="Browse files…", height=32,
            fg_color=GREEN, hover_color=GREEN2,
            font=FONT_BODY,
            command=self._import_files,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row, text="Import folder…", height=32,
            fg_color="transparent", border_width=1, border_color=BORDER,
            font=FONT_BODY, text_color=DIM,
            command=self._import_folder,
        ).pack(side="left")

        # Pack selector
        sel_row = ctk.CTkFrame(self, fg_color="transparent")
        sel_row.pack(fill="x", padx=20, pady=6)
        label(sel_row, "Active pack:").pack(side="left")

        self._pack_var = ctk.StringVar(value=self.state.active_pack)
        self._pack_menu = ctk.CTkOptionMenu(
            sel_row, values=self.state.list_packs(),
            variable=self._pack_var,
            fg_color=CARD, button_color=GREEN, button_hover_color=GREEN2,
            dropdown_fg_color=CARD,
            font=FONT_BODY,
            command=self._set_pack,
        )
        self._pack_menu.pack(side="left", padx=10)

        ctk.CTkButton(
            sel_row, text="Refresh", width=70, height=28,
            fg_color="transparent", border_width=1, border_color=BORDER,
            font=FONT_SMALL, text_color=DIM,
            command=self._refresh_packs,
        ).pack(side="left")

        # File list
        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", label_text="Files in active pack")
        self._scroll.pack(fill="both", expand=True, padx=20, pady=(8, 16))
        
        self._files_frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
        self._files_frame.pack(fill="both", expand=True)
        
        self._render_files()

    def _render_files(self):
        # Update dropdown in case pack changed elsewhere
        if hasattr(self, "_pack_var"):
            self._pack_var.set(self.state.active_pack)

        for w in self._files_frame.winfo_children():
            w.destroy()
        pack_dir = self.state.get_pack_dir(self.state.active_pack)
        if not pack_dir.exists():
            muted_label(self._files_frame, "No files yet. Add sounds from the Hub or import your own.").pack(pady=20)
            return
        files = sorted(pack_dir.glob("*.*"))
        audio_ext = {".wav", ".mp3", ".ogg", ".flac"}
        files = [f for f in files if f.suffix.lower() in audio_ext]
        if not files:
            muted_label(self._files_frame, "No audio files in this pack yet.").pack(pady=20)
            return
        for f in files:
            row = ctk.CTkFrame(self._files_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            label(row, f.name, font=FONT_SMALL).pack(side="left")
            size_kb = f.stat().st_size // 1024
            muted_label(row, f"{size_kb} KB").pack(side="right", padx=8)
            ctk.CTkButton(
                row, text="✕", width=24, height=24,
                fg_color="transparent", border_width=0,
                font=FONT_SMALL, text_color=MUTED,
                command=lambda fp=f: self._delete_file(fp),
            ).pack(side="right")

    def _import_files(self):
        files = filedialog.askopenfilenames(
            title="Select sound files",
            filetypes=[("Audio files", "*.wav *.mp3 *.ogg *.flac"), ("All files", "*.*")],
        )
        if not files:
            return
        pack_name = self.state.active_pack
        if pack_name == "default":
            pack_name = "my_sounds"
            self.state.active_pack = pack_name
        dest = PACKS_PATH / pack_name
        dest.mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copy2(f, dest / Path(f).name)
        self._refresh_packs()

    def _import_folder(self):
        folder = filedialog.askdirectory(title="Select folder with sound files")
        if not folder:
            return
        pack_name = Path(folder).name
        dest = PACKS_PATH / pack_name
        dest.mkdir(parents=True, exist_ok=True)
        for ext in ["*.wav", "*.mp3", "*.ogg", "*.flac"]:
            for f in Path(folder).glob(ext):
                shutil.copy2(f, dest / f.name)
        self.state.active_pack = pack_name
        self._refresh_packs()

    def _set_pack(self, name: str):
        self.state.active_pack = name
        self._render_files()

    def _refresh_packs(self):
        packs = self.state.list_packs()
        self._pack_menu.configure(values=packs)
        self._render_files()

    def _delete_file(self, fp: Path):
        if messagebox.askyesno("Delete", f"Remove {fp.name} from pack?"):
            fp.unlink(missing_ok=True)
            self._render_files()


# ══════════════════════════════════════════════════════════════════════════════
#  KEY MAPPING TAB
# ══════════════════════════════════════════════════════════════════════════════

class KeyMappingTab(ctk.CTkFrame):
    KEYS = [
        ("default", "All keys (default)"),
        ("space",   "Spacebar"),
        ("enter",   "Enter"),
        ("backspace", "Backspace"),
    ]

    def __init__(self, parent, state: AppState):
        super().__init__(parent, fg_color="transparent")
        self.state = state
        self._labels = {}
        self._build()
        self.state.subscribe(self._refresh_mappings)

    def _build(self):
        label(self, "Per-key sound assignment",
              font=("DM Sans", 15, "bold")).pack(anchor="w", padx=20, pady=(20, 4))
        muted_label(self, "Assign a specific sound file to each key group. Leave blank to use the active pack.").pack(anchor="w", padx=20, pady=(0, 12))

        # Pitch variation
        pv_card = card_frame(self)
        pv_card.pack(fill="x", padx=20, pady=(0, 10))
        pv = ctk.CTkFrame(pv_card, fg_color="transparent")
        pv.pack(fill="x", padx=16, pady=14)
        row = ctk.CTkFrame(pv, fg_color="transparent")
        row.pack(fill="x")
        label(row, "Pitch randomness").pack(side="left")
        self._pv_val = label(row, f"{int(self.state.pitch_variation*100)}%", color=GREEN)
        self._pv_val.pack(side="right")
        muted_label(pv, "Adds subtle pitch variation so each keypress sounds unique").pack(anchor="w", pady=(4, 8))
        sl = ctk.CTkSlider(
            pv, from_=0, to=0.25,
            number_of_steps=25,
            progress_color=GREEN, button_color=GREEN, button_hover_color=GREEN2,
            command=self._pv_changed,
        )
        sl.set(self.state.pitch_variation)
        sl.pack(fill="x")

        # Per-key rows
        for key_id, key_label in self.KEYS:
            self._key_row(key_id, key_label)

    def _key_row(self, key_id: str, key_label: str):
        row = card_frame(self)
        row.pack(fill="x", padx=20, pady=4)
        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=12)

        label(inner, key_label, font=("DM Sans", 12, "bold")).pack(side="left")

        current = self.state.key_sounds.get(key_id)
        cur_text = Path(current).name if current else "Using pack default"

        self._labels[key_id] = muted_label(inner, cur_text)
        self._labels[key_id].pack(side="left", padx=12)

        btn_frame = ctk.CTkFrame(inner, fg_color="transparent")
        btn_frame.pack(side="right")

        def _browse(k=key_id):
            f = filedialog.askopenfilename(
                title=f"Sound for {k}",
                initialdir=self.state.get_pack_dir(self.state.active_pack),
                filetypes=[("Audio", "*.wav *.mp3 *.ogg *.flac"), ("All", "*.*")],
            )
            if f:
                self.state.set_key_sound(k, f)

        def _clear(k=key_id):
            self.state.set_key_sound(k, None)

        ctk.CTkButton(
            btn_frame, text="Browse…", width=80, height=28,
            fg_color="transparent", border_width=1, border_color=BORDER,
            font=FONT_SMALL, text_color=DIM,
            command=_browse,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            btn_frame, text="Clear", width=54, height=28,
            fg_color="transparent", border_width=1, border_color=BORDER,
            font=FONT_SMALL, text_color=MUTED,
            command=_clear,
        ).pack(side="left")

    def _pv_changed(self, v):
        self.state.pitch_variation = v
        self._pv_val.configure(text=f"{int(v*100)}%")

    def _refresh_mappings(self):
        for key_id, lbl in self._labels.items():
            current = self.state.key_sounds.get(key_id)
            cur_text = Path(current).name if current else "Using pack default"
            lbl.configure(text=cur_text)


# ══════════════════════════════════════════════════════════════════════════════
#  SETTINGS TAB
# ══════════════════════════════════════════════════════════════════════════════

class SettingsTab(ctk.CTkFrame):
    def __init__(self, parent, state: AppState):
        super().__init__(parent, fg_color="transparent")
        self.state = state
        self._build()

    def _build(self):
        label(self, "Settings", font=("DM Sans", 15, "bold")).pack(anchor="w", padx=20, pady=(20, 12))

        self._toggle_row("Start on system boot", self.state.start_on_boot, self._set_boot)
        self._toggle_row("Auto-mute during calls (detects mic usage)", self.state.mute_on_call, self._set_call)

        # Credits
        cred_card = card_frame(self)
        cred_card.pack(fill="x", padx=20, pady=(16, 6))
        cr = ctk.CTkFrame(cred_card, fg_color="transparent")
        cr.pack(fill="x", padx=16, pady=14)
        label(cr, "Sound credits & attribution").pack(anchor="w")
        muted_label(cr, "Auto-saved when you download from Freesound").pack(anchor="w", pady=(3, 10))
        ctk.CTkButton(
            cr, text="Open credits.json", height=28,
            fg_color="transparent", border_width=1, border_color=BORDER,
            font=FONT_SMALL, text_color=DIM,
            command=self._open_credits,
        ).pack(anchor="w")

        # Paths
        path_card = card_frame(self)
        path_card.pack(fill="x", padx=20, pady=6)
        pr = ctk.CTkFrame(path_card, fg_color="transparent")
        pr.pack(fill="x", padx=16, pady=14)
        label(pr, "Data locations").pack(anchor="w", pady=(0, 8))
        from app.state import CONFIG_PATH, PACKS_PATH, CREDITS_PATH
        for name, path in [("Config", CONFIG_PATH), ("Packs", PACKS_PATH), ("Credits", CREDITS_PATH)]:
            row = ctk.CTkFrame(pr, fg_color="transparent")
            row.pack(fill="x", pady=2)
            muted_label(row, f"{name}:").pack(side="left", padx=(0, 8))
            label(row, str(path), font=FONT_MONO).pack(side="left")

        # About
        about_card = card_frame(self)
        about_card.pack(fill="x", padx=20, pady=(16, 20))
        ab = ctk.CTkFrame(about_card, fg_color="transparent")
        ab.pack(padx=16, pady=14)
        label(ab, "Clackify v1.0", font=("DM Sans", 13, "bold")).pack(anchor="w")
        muted_label(ab, "Open-source typing sound injector. Sound library powered by Freesound.org (CC licensed).").pack(anchor="w", pady=(4, 0))

    def _toggle_row(self, text: str, initial: bool, command):
        row = card_frame(self)
        row.pack(fill="x", padx=20, pady=4)
        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)
        label(inner, text).pack(side="left")
        sw = ctk.CTkSwitch(
            inner, text="", onvalue=True, offvalue=False,
            progress_color=GREEN, button_color=GREEN, button_hover_color=GREEN2,
            command=lambda s=None: command(sw.get()),
        )
        sw.pack(side="right")
        if initial:
            sw.select()

    def _set_boot(self, v):
        self.state.start_on_boot = v

    def _set_call(self, v):
        self.state.mute_on_call = v

    def _open_credits(self):
        from app.state import CREDITS_PATH
        import os, sys
        if sys.platform == "win32":
            os.startfile(str(CREDITS_PATH))
        elif sys.platform == "darwin":
            os.system(f"open '{CREDITS_PATH}'")
        else:
            os.system(f"xdg-open '{CREDITS_PATH}'")


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN APP WINDOW
# ══════════════════════════════════════════════════════════════════════════════

class ClackifyApp:
    def __init__(self, state: AppState, listener: KeyListener):
        self.state = state
        self.listener = listener
        self.root = None

    def run(self):
        self.root = ctk.CTk()
        self.root.title("Clackify")
        self.root.geometry("720x560")
        self.root.minsize(680, 500)
        self.root.configure(fg_color=BG)

        # Set window icon
        try:
            icon_path = Path(__file__).parent.parent / "assets" / "icon.ico"
            if icon_path.exists():
                self.root.iconbitmap(str(icon_path))
        except Exception:
            pass

        self._build()
        self.root.mainloop()

    def _build(self):
        # Sidebar
        sidebar = ctk.CTkFrame(self.root, width=160, fg_color=SIDEBAR_BG,
                               corner_radius=0, border_width=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Logo
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=16, pady=(24, 20))
        
        try:
            from PIL import Image
            icon_path = Path(__file__).parent.parent / "key.png"
            logo_img = Image.open(icon_path)
            # Maintain aspect ratio within 28x28
            w, h = logo_img.size
            ratio = min(28/w, 28/h)
            new_size = (int(w * ratio), int(h * ratio))
            logo_ctk = ctk.CTkImage(light_image=logo_img, dark_image=logo_img, size=new_size)
            ctk.CTkLabel(logo_frame, image=logo_ctk, text="").pack(side="left")
        except Exception:
            ctk.CTkLabel(
                logo_frame, text="⌨",
                font=("DM Sans", 28), text_color=GREEN,
            ).pack(side="left")

        label(logo_frame, "Clackify", font=("DM Sans", 16, "bold")).pack(side="left", padx=8)

        # Nav
        self._nav_btns = {}
        self._content = ctk.CTkFrame(self.root, fg_color=BG, corner_radius=0)
        self._content.pack(side="right", fill="both", expand=True)

        self._pages = {}

        nav_items = [
            ("dashboard", "Dashboard"),
            ("hub",       "Sound Hub"),
            ("packs",     "My Packs"),
            ("mapping",   "Key Mapping"),
            ("settings",  "Settings"),
        ]

        for page_id, page_label in nav_items:
            btn = ctk.CTkButton(
                sidebar,
                text=page_label,
                anchor="w",
                height=36,
                fg_color="transparent",
                hover_color=BORDER,
                text_color=DIM,
                font=("DM Sans", 12),
                corner_radius=8,
                command=lambda p=page_id: self._show(p),
            )
            btn.pack(fill="x", padx=8, pady=2)
            self._nav_btns[page_id] = btn

        # Build pages lazily
        self._page_classes = {
            "dashboard": lambda: DashboardTab(self._content, self.state, self.listener),
            "hub":       lambda: SoundHubTab(self._content, self.state),
            "packs":     lambda: MyPacksTab(self._content, self.state),
            "mapping":   lambda: KeyMappingTab(self._content, self.state),
            "settings":  lambda: SettingsTab(self._content, self.state),
        }

        self._show("dashboard")

    def _show(self, page_id: str):
        # Highlight active nav btn
        for pid, btn in self._nav_btns.items():
            is_active = pid == page_id
            btn.configure(
                fg_color=BORDER if is_active else "transparent",
                text_color=TEXT if is_active else DIM,
                font=("DM Sans", 12, "bold" if is_active else "normal"),
                border_width=1 if is_active else 0,
                border_color=GREEN if is_active else SIDEBAR_BG
            )

        # Hide all pages
        for p in self._pages.values():
            p.pack_forget()

        # Build page if not yet built
        if page_id not in self._pages:
            self._pages[page_id] = self._page_classes[page_id]()

        self._pages[page_id].pack(fill="both", expand=True)
