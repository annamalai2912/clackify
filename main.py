"""
Clackify — Typing Sound Injector
Entry point: launches tray icon + GUI
"""
import sys
import threading
from app.tray import ClackifyTray
from app.listener import KeyListener
from app.state import AppState

def main():
    state = AppState()
    listener = KeyListener(state)
    tray = ClackifyTray(state, listener)

    listener_thread = threading.Thread(target=listener.start, daemon=True)
    listener_thread.start()

    tray.run()

if __name__ == "__main__":
    main()
