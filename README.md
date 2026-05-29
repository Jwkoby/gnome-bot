# 🤖 Jumpscare Bot – Setup-Anleitung

Ein Discord-Bot, der zufällig in einen Sprachkanal joint, einen Sound abspielt und wieder geht.

---

## 📋 Voraussetzungen

- **Python 3.10+** installiert
- **FFmpeg** installiert (für Audio)
- Ein Discord-Bot-Token

---

## 1️⃣ Discord Bot erstellen

1. Gehe zu https://discord.com/developers/applications
2. Klicke **"New Application"** → Namen vergeben → **Create**
3. Links auf **"Bot"** → **"Add Bot"**
4. Unter **"Token"** → **"Reset Token"** → Token kopieren und sicher aufbewahren
5. Unter **"Privileged Gateway Intents"** folgendes aktivieren:
   - ✅ **Server Members Intent**
   - ✅ **Voice States** (automatisch aktiv)
6. Links auf **"OAuth2" → "URL Generator"**:
   - Scopes: ✅ `bot`
   - Bot Permissions: ✅ `Connect`, ✅ `Speak`, ✅ `View Channels`
7. Generierten Link öffnen → Bot zu deinem Server einladen

---

## 2️⃣ FFmpeg installieren

**Linux (Ubuntu/Debian):**
```bash
sudo apt update && sudo apt install ffmpeg -y
```

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
- Download von https://ffmpeg.org/download.html
- In PATH eintragen (oder ffmpeg.exe ins Bot-Verzeichnis legen)

---

## 3️⃣ Bot einrichten

```bash
# Ins Projektverzeichnis wechseln
cd discord-bot

# Abhängigkeiten installieren
pip install -r requirements.txt

# Sounds-Ordner erstellen und eigene .mp3/.wav Dateien reinkopieren
mkdir sounds
# → Lege hier deine Sound-Dateien ab!
```

---

## 4️⃣ Bot starten

```bash
python start.py
```

Dann im Browser öffnen: **http://localhost:5000**

Dort kannst du:
- 🔑 Bot-Token eingeben
- 📢 Voice Channel ID eintragen
- ⏱ Intervall einstellen (z.B. 60–120 Minuten)
- ▶️ Bot aktivieren/pausieren

---

## 🔍 Voice Channel ID herausfinden

1. Discord öffnen → Einstellungen → **Erweitert** → **Entwicklermodus** aktivieren
2. Rechtsklick auf den gewünschten Sprachkanal → **"ID kopieren"**

---

## 🔁 Autostart (Linux, optional)

Damit der Bot nach einem Neustart automatisch startet, kannst du einen systemd-Service einrichten:

```bash
sudo nano /etc/systemd/system/jumpscare-bot.service
```

Inhalt:
```ini
[Unit]
Description=Jumpscare Discord Bot
After=network.target

[Service]
WorkingDirectory=/PFAD/ZUM/discord-bot
ExecStart=/usr/bin/python3 start.py
Restart=on-failure
User=DEIN_BENUTZER

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable jumpscare-bot
sudo systemctl start jumpscare-bot
```

---

## 📁 Projektstruktur

```
discord-bot/
├── bot.py          # Bot-Logik
├── webui.py        # Web-Interface
├── start.py        # Startet beides zusammen
├── requirements.txt
├── config.json     # Wird automatisch erstellt
└── sounds/         # Deine Sound-Dateien hier ablegen
    ├── sound1.mp3
    └── sound2.wav
```

---

## ❓ Häufige Probleme

| Problem | Lösung |
|---|---|
| `opus not loaded` | `pip install PyNaCl` |
| Kein Sound | FFmpeg nicht installiert oder nicht im PATH |
| Bot joint nicht | Voice Channel ID prüfen, Bot hat keine Rechte |
| `discord.errors.LoginFailure` | Token falsch oder abgelaufen |
