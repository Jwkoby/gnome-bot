import discord
import asyncio
import random
import os
import json
import logging
from discord.ext import commands, tasks

# --- Logging ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

# --- Config laden ---
CONFIG_FILE = "config.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {
        "token": "",
        "voice_channel_id": 0,
        "min_interval": 60,
        "max_interval": 120,
        "sounds_folder": "sounds",
        "enabled": True
    }

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

config = load_config()

# --- Bot Setup ---
intents = discord.Intents.default()
intents.voice_states = True
intents.guilds = True
bot = commands.Bot(command_prefix="!", intents=intents)

next_join_in = None  # Sekunden bis zum nächsten Join (für UI)

def get_random_sound():
    folder = config.get("sounds_folder", "sounds")
    if not os.path.exists(folder):
        return None
    files = [f for f in os.listdir(folder) if f.endswith((".mp3", ".wav", ".ogg"))]
    if not files:
        return None
    return os.path.join(folder, random.choice(files))

async def jumpscare_loop():
    global next_join_in
    await bot.wait_until_ready()
    log.info("Jumpscare-Loop gestartet.")

    while not bot.is_closed():
        cfg = load_config()

        if not cfg.get("enabled", True):
            next_join_in = None
            await asyncio.sleep(30)
            continue

        min_i = int(cfg.get("min_interval", 60)) * 60
        max_i = int(cfg.get("max_interval", 120)) * 60
        wait = random.randint(min_i, max_i)
        next_join_in = wait
        log.info(f"Nächster Join in {wait // 60} Minuten und {wait % 60} Sekunden.")

        # Countdown
        while next_join_in > 0:
            await asyncio.sleep(1)
            next_join_in -= 1
            if not load_config().get("enabled", True):
                break

        if not load_config().get("enabled", True):
            continue

        cfg = load_config()
        channel_id = int(cfg.get("voice_channel_id", 0))
        if channel_id == 0:
            log.warning("Kein Voice-Channel konfiguriert.")
            continue

        channel = bot.get_channel(channel_id)
        if channel is None or not isinstance(channel, discord.VoiceChannel):
            log.warning(f"Channel {channel_id} nicht gefunden oder kein Voice-Channel.")
            continue

        if len(channel.members) == 0:
            log.info("Niemand im Channel, überspringe.")
            continue

        sound_file = get_random_sound()
        if sound_file is None:
            log.warning("Keine Sound-Dateien gefunden in: " + cfg.get("sounds_folder", "sounds"))
            continue

        log.info(f"Joine {channel.name} und spiele {sound_file}")
        try:
            vc = await channel.connect()
            source = discord.FFmpegPCMAudio(sound_file)
            vc.play(source)

            while vc.is_playing():
                await asyncio.sleep(0.5)

            await vc.disconnect()
            log.info("Sound fertig, disconnected.")
        except Exception as e:
            log.error(f"Fehler beim Abspielen: {e}")
            try:
                if vc and vc.is_connected():
                    await vc.disconnect()
            except:
                pass

@bot.event
async def on_ready():
    log.info(f"Bot eingeloggt als {bot.user} (ID: {bot.user.id})")
    bot.loop.create_task(jumpscare_loop())

def get_status():
    """Wird von der Web-UI abgefragt."""
    return {
        "next_join_in": next_join_in,
        "config": load_config()
    }

if __name__ == "__main__":
    token = config.get("token", "")
    if not token:
        print("FEHLER: Kein Bot-Token in config.json! Bitte zuerst die Web-UI öffnen oder config.json manuell befüllen.")
    else:
        bot.run(token)
