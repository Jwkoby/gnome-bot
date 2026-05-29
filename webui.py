from flask import Flask, render_template_string, request, jsonify, redirect
import json
import os
import asyncio
import threading

app = Flask(__name__)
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

def get_sound_files():
    cfg = load_config()
    folder = cfg.get("sounds_folder", "sounds")
    if not os.path.exists(folder):
        return []
    return [f for f in os.listdir(folder) if f.endswith((".mp3", ".wav", ".ogg"))]

HTML = """
<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>🤖 Jumpscare Bot</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', sans-serif;
      background: #1a1a2e;
      color: #e0e0e0;
      min-height: 100vh;
      padding: 30px 20px;
    }
    h1 { text-align: center; font-size: 2rem; margin-bottom: 8px; color: #7289da; }
    .subtitle { text-align: center; color: #888; margin-bottom: 30px; font-size: 0.9rem; }
    .card {
      background: #16213e;
      border-radius: 12px;
      padding: 24px;
      margin: 0 auto 20px;
      max-width: 600px;
      border: 1px solid #2a2a4a;
    }
    .card h2 { font-size: 1rem; color: #7289da; margin-bottom: 16px; text-transform: uppercase; letter-spacing: 1px; }
    label { display: block; font-size: 0.85rem; color: #aaa; margin-bottom: 6px; }
    input[type=text], input[type=number], input[type=password] {
      width: 100%;
      background: #0f0f23;
      border: 1px solid #3a3a5a;
      border-radius: 8px;
      padding: 10px 14px;
      color: #e0e0e0;
      font-size: 0.95rem;
      margin-bottom: 16px;
      outline: none;
      transition: border-color 0.2s;
    }
    input:focus { border-color: #7289da; }
    .row { display: flex; gap: 12px; }
    .row > div { flex: 1; }
    button {
      background: #7289da;
      color: white;
      border: none;
      border-radius: 8px;
      padding: 11px 24px;
      font-size: 0.95rem;
      cursor: pointer;
      transition: background 0.2s;
      width: 100%;
    }
    button:hover { background: #5b6eae; }
    button.danger  { background: #e74c3c; }
    button.danger:hover  { background: #c0392b; }
    button.success { background: #27ae60; }
    button.success:hover { background: #1e8449; }
    button.warning { background: #e67e22; }
    button.warning:hover { background: #ca6f1e; }
    button:disabled { opacity: 0.5; cursor: not-allowed; }
    .toggle-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
    .toggle-label { font-size: 0.95rem; }
    .toggle { position: relative; width: 48px; height: 26px; }
    .toggle input { opacity: 0; width: 0; height: 0; }
    .slider {
      position: absolute; cursor: pointer;
      top: 0; left: 0; right: 0; bottom: 0;
      background: #3a3a5a; border-radius: 26px; transition: 0.3s;
    }
    .slider:before {
      content: ""; position: absolute;
      height: 20px; width: 20px;
      left: 3px; bottom: 3px;
      background: white; border-radius: 50%; transition: 0.3s;
    }
    input:checked + .slider { background: #27ae60; }
    input:checked + .slider:before { transform: translateX(22px); }
    .status-box {
      background: #0f0f23;
      border-radius: 8px;
      padding: 14px;
      font-size: 0.9rem;
      color: #aaa;
      margin-bottom: 16px;
      border: 1px solid #2a2a4a;
    }
    .status-box span { color: #7289da; font-weight: bold; }
    .sounds-list {
      background: #0f0f23;
      border-radius: 8px;
      padding: 10px;
      margin-bottom: 16px;
      border: 1px solid #2a2a4a;
      max-height: 150px;
      overflow-y: auto;
    }
    .sound-item { padding: 6px 10px; border-radius: 6px; font-size: 0.85rem; color: #ccc; }
    .sound-item:nth-child(odd) { background: #16213e; }
    .flash {
      text-align: center;
      padding: 10px;
      border-radius: 8px;
      margin: 0 auto 16px;
      max-width: 600px;
      background: #27ae60;
      color: white;
      font-size: 0.9rem;
      display: {% if flash %}block{% else %}none{% endif %};
    }
    .test-result {
      margin-top: 12px;
      padding: 10px 14px;
      border-radius: 8px;
      font-size: 0.9rem;
      display: none;
    }
    .test-result.ok  { background: #1e4d2b; color: #2ecc71; border: 1px solid #27ae60; }
    .test-result.err { background: #4d1e1e; color: #e74c3c; border: 1px solid #c0392b; }
  </style>
</head>
<body>
  <h1>🤖 Jumpscare Bot</h1>
  <p class="subtitle">Discord Bot Steuerung</p>

  <div class="flash">{{ flash }}</div>

  <form method="POST" action="/save">

    <!-- Status -->
    <div class="card">
      <h2>📊 Status</h2>
      <div class="status-box">
        Bot ist: <span>{{ "✅ Aktiv" if cfg.enabled else "⏸ Pausiert" }}</span>
        &nbsp;|&nbsp;
        Sounds gefunden: <span>{{ sound_count }}</span>
        {% if next_join %}
        &nbsp;|&nbsp; Nächster Join in: <span id="countdown">{{ next_join }}s</span>
        {% endif %}
      </div>
      <div class="toggle-row">
        <span class="toggle-label">Bot aktiviert</span>
        <label class="toggle">
          <input type="checkbox" name="enabled" {% if cfg.enabled %}checked{% endif %}>
          <span class="slider"></span>
        </label>
      </div>
    </div>

    <!-- Credentials -->
    <div class="card">
      <h2>🔑 Bot-Konfiguration</h2>
      <label>Bot Token</label>
      <input type="password" name="token" value="{{ cfg.token }}" placeholder="Dein Discord Bot Token">
      <label>Voice Channel ID</label>
      <input type="text" name="voice_channel_id" value="{{ cfg.voice_channel_id }}" placeholder="z.B. 123456789012345678">
    </div>

    <!-- Timing -->
    <div class="card">
      <h2>⏱ Intervall</h2>
      <div class="row">
        <div>
          <label>Minimum (Minuten)</label>
          <input type="number" name="min_interval" value="{{ cfg.min_interval }}" min="1">
        </div>
        <div>
          <label>Maximum (Minuten)</label>
          <input type="number" name="max_interval" value="{{ cfg.max_interval }}" min="1">
        </div>
      </div>
    </div>

    <!-- Sounds -->
    <div class="card">
      <h2>🔊 Sounds</h2>
      <label>Sounds-Ordner Pfad</label>
      <input type="text" name="sounds_folder" value="{{ cfg.sounds_folder }}" placeholder="sounds">
      {% if sounds %}
      <div class="sounds-list">
        {% for s in sounds %}
        <div class="sound-item">🎵 {{ s }}</div>
        {% endfor %}
      </div>
      {% else %}
      <div class="sounds-list"><div class="sound-item" style="color:#e74c3c">Keine .mp3/.wav/.ogg Dateien gefunden!</div></div>
      {% endif %}
    </div>

    <div style="max-width:600px;margin:0 auto;">
      <button type="submit" class="success">💾 Speichern</button>
    </div>
  </form>

  <!-- Test -->
  <div class="card" style="margin-top:20px;">
    <h2>🧪 Test</h2>
    <p style="font-size:0.85rem;color:#aaa;margin-bottom:14px;">
      Bot joint sofort den konfigurierten Kanal und spielt einen zufälligen Sound ab – zum Testen ob alles funktioniert.
    </p>
    <button class="warning" type="button" id="testBtn" onclick="triggerTest()">▶ Jetzt testen</button>
    <div class="test-result" id="testResult"></div>
  </div>

  <script>
    // Countdown
    let el = document.getElementById('countdown');
    if (el) {
      let secs = parseInt(el.textContent);
      setInterval(() => {
        if (secs > 0) secs--;
        let m = Math.floor(secs / 60), s = secs % 60;
        el.textContent = m + 'm ' + (s < 10 ? '0' : '') + s + 's';
      }, 1000);
    }

    // Test-Button
    async function triggerTest() {
      const btn = document.getElementById('testBtn');
      const res = document.getElementById('testResult');
      btn.disabled = true;
      btn.textContent = '⏳ Verbinde...';
      res.style.display = 'none';

      try {
        const r = await fetch('/api/test', { method: 'POST' });
        const data = await r.json();
        res.style.display = 'block';
        if (data.ok) {
          res.className = 'test-result ok';
          res.textContent = '✅ ' + data.message;
        } else {
          res.className = 'test-result err';
          res.textContent = '❌ ' + data.message;
        }
      } catch(e) {
        res.style.display = 'block';
        res.className = 'test-result err';
        res.textContent = '❌ Verbindungsfehler zur Web-UI';
      }

      btn.disabled = false;
      btn.textContent = '▶ Jetzt testen';
    }
  </script>
</body>
</html>
"""

def get_next_join():
    try:
        import bot as botmodule
        return botmodule.next_join_in
    except:
        return None

@app.route("/")
def index():
    cfg = load_config()
    sounds = get_sound_files()
    flash = request.args.get("saved", "")
    flash_msg = "✅ Einstellungen gespeichert!" if flash else ""
    return render_template_string(HTML,
        cfg=cfg,
        sounds=sounds,
        sound_count=len(sounds),
        next_join=get_next_join(),
        flash=flash_msg
    )

@app.route("/save", methods=["POST"])
def save():
    cfg = load_config()
    cfg["token"] = request.form.get("token", "").strip()
    cfg["voice_channel_id"] = int(request.form.get("voice_channel_id", 0) or 0)
    cfg["min_interval"] = int(request.form.get("min_interval", 60) or 60)
    cfg["max_interval"] = int(request.form.get("max_interval", 120) or 120)
    cfg["sounds_folder"] = request.form.get("sounds_folder", "sounds").strip()
    cfg["enabled"] = "enabled" in request.form
    if cfg["min_interval"] > cfg["max_interval"]:
        cfg["min_interval"], cfg["max_interval"] = cfg["max_interval"], cfg["min_interval"]
    save_config(cfg)
    return redirect("/?saved=1")

@app.route("/api/status")
def api_status():
    cfg = load_config()
    return jsonify({
        "enabled": cfg.get("enabled"),
        "next_join_in": get_next_join(),
        "sound_count": len(get_sound_files())
    })

@app.route("/api/test", methods=["POST"])
def api_test():
    """Löst sofortigen Jumpscare aus (für Testzwecke)."""
    try:
        import bot as botmodule
        import discord

        bot = botmodule.bot
        cfg = load_config()
        channel_id = int(cfg.get("voice_channel_id", 0))

        if channel_id == 0:
            return jsonify({"ok": False, "message": "Kein Voice Channel konfiguriert."})

        sound_file = botmodule.get_random_sound()
        if sound_file is None:
            return jsonify({"ok": False, "message": "Keine Sound-Dateien gefunden."})

        async def do_test():
            channel = bot.get_channel(channel_id)
            if channel is None:
                return False, "Channel nicht gefunden – ist der Bot online und der Token korrekt?"
            if not isinstance(channel, discord.VoiceChannel):
                return False, "Die angegebene ID ist kein Voice Channel."
            if len(channel.members) == 0:
                return False, "Niemand ist im Voice Channel – bitte erst selbst beitreten!"
            try:
                vc = await channel.connect()
                source = discord.FFmpegPCMAudio(sound_file)
                vc.play(source)
                while vc.is_playing():
                    await asyncio.sleep(0.5)
                await vc.disconnect()
                return True, f"Sound '{os.path.basename(sound_file)}' erfolgreich abgespielt!"
            except Exception as e:
                try:
                    if vc and vc.is_connected():
                        await vc.disconnect()
                except:
                    pass
                return False, f"Fehler: {str(e)}"

        future = asyncio.run_coroutine_threadsafe(do_test(), bot.loop)
        ok, message = future.result(timeout=30)
        return jsonify({"ok": ok, "message": message})

    except Exception as e:
        return jsonify({"ok": False, "message": f"Interner Fehler: {str(e)}"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
