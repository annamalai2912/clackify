# Clackify ⌨️✨
**The ultimate typing sound injector** — making every keystroke a satisfying experience.

Clackify is a lightweight, high-performance desktop application that plays high-fidelity mechanical keyboard sounds as you type. It features a modern, glassmorphism-inspired UI, a deep integration with Freesound.org, and advanced per-key mapping.

![License](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![UI](https://img.shields.io/badge/UI-CustomTkinter-blueviolet)

---

## ✨ Features
- **Glassmorphism UI**: A sleek, modern interface with slate-navy tones and vibrant green accents.
- **Sound Hub 2.0**: A neat, 2-column grid layout to browse and download thousands of sounds from Freesound.org.
- **Per-Key Mapping**: Assign unique sounds to Spacebar, Enter, and Backspace.
- **Pitch Variation**: Subtle ±0–25% random pitch shifts make every keypress sound unique.
- **Auto-Attribution**: Automatically saves license and author credits to `credits.json` for every sound you download.
- **Local Privacy**: No data leaves your machine. Mic detection for auto-mute is processed entirely locally.
- **System Tray**: Runs silently in the background; toggle or quit with a right-click.

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup Sounds
Drop your `.wav` or `.mp3` files into `sfx/default/`. The app looks for:
- `click.wav` (Default)
- `space.wav`
- `enter.wav`
- `backspace.wav`

### 3. Run the App
```bash
python main.py
```
Look for the **Key icon** in your system tray!

---

## 🎧 Using the Sound Hub
Clackify connects directly to Freesound's library of millions of CC-licensed sounds.

1. **Get a Key**: Register at [Freesound API](https://freesound.org/apiv2/apply/).
2. **Configure**: Paste your API key in the **Sound Hub** tab.
3. **Search & Add**: Search for "thock", "cherry mx", or "typewriter". Use the grid view to preview and assign sounds to your active pack.

---

## 📦 Packaging & Distribution

### Build Standalone Executable (Windows)
```bash
# Generate the optimized .exe
pyinstaller clackify.spec
```
The output will be available at `dist/Clackify.exe`.

### Build Installer (Inno Setup)
We have included an `installer.iss` script to create a professional Windows installer.
1. Install [Inno Setup](https://jrsoftware.org/).
2. Compile `installer.iss`.
3. It will generate `dist/installer/Clackify_Setup_v1.0.exe` with your **Terms & Conditions** included.

---

## 🛠️ Project Structure
```
clackify/
├── main.py              # Entry point
├── TERMS.txt            # License & EULA
├── installer.iss        # Inno Setup Script
├── clackify.spec        # PyInstaller build config
├── key.png              # Custom branding asset
├── assets/
│   └── icon.ico         # App icon for Windows
├── app/
│   ├── gui.py           # Glassmorphism UI & Sound Hub Grid
│   ├── tray.py          # Tray icon with grayscale toggle
│   ├── audio.py         # Sound engine
│   └── state.py         # Persistent configuration
└── sfx/default/         # Default sounds
```

---

## 📜 License
This project is licensed under the MIT License. Sound assets are subject to their respective Creative Commons licenses as documented in the auto-generated `credits.json`.
