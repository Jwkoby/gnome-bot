#!/usr/bin/env python3
"""
Startet Bot und Web-UI gleichzeitig.
"""
import subprocess
import sys
import os

def main():
    print("🤖 Starte Jumpscare Bot + Web-UI...")
    print("📡 Web-UI erreichbar unter: http://localhost:5000")
    print("Drücke Ctrl+C zum Beenden.\n")

    bot_proc = subprocess.Popen([sys.executable, "bot.py"])
    ui_proc  = subprocess.Popen([sys.executable, "webui.py"])

    try:
        bot_proc.wait()
    except KeyboardInterrupt:
        print("\nBeende alle Prozesse...")
        bot_proc.terminate()
        ui_proc.terminate()

if __name__ == "__main__":
    main()
