#!/usr/bin/env bash
# =============================================================================
#  Jumpscare Discord Bot – Proxmox LXC Installer
#  Führe dieses Script auf dem Proxmox HOST (nicht in einer VM) aus:
#  bash -c "$(curl -fsSL https://raw.githubusercontent.com/DEIN-USER/DEIN-REPO/main/install.sh)"
# =============================================================================

set -euo pipefail

# --- Farben ---
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

# --- Konfiguration ---
CT_ID=""                         # wird automatisch gewählt
CT_HOSTNAME="discord-bot"
CT_MEMORY=256
CT_SWAP=256
CT_DISK=4
CT_CORES=1
CT_BRIDGE="vmbr0"
CT_IP="dhcp"                     # oder z.B. "192.168.1.50/24"
CT_GW=""                         # Gateway, nur wenn CT_IP nicht dhcp
TEMPLATE_STORAGE="local"
ROOTFS_STORAGE="local-lvm"
GITHUB_RAW="https://raw.githubusercontent.com/Jwkoby/gnome-bot/main"

# =============================================================================

header() {
  echo -e "\n${CYAN}${BOLD}╔══════════════════════════════════════════╗${NC}"
  echo -e "${CYAN}${BOLD}║     🤖  Jumpscare Discord Bot Setup      ║${NC}"
  echo -e "${CYAN}${BOLD}╚══════════════════════════════════════════╝${NC}\n"
}

info()    { echo -e "${CYAN}  ℹ️  $1${NC}"; }
success() { echo -e "${GREEN}  ✅  $1${NC}"; }
warn()    { echo -e "${YELLOW}  ⚠️  $1${NC}"; }
error()   { echo -e "${RED}  ❌  $1${NC}"; exit 1; }
step()    { echo -e "\n${BOLD}▶  $1${NC}"; }

# =============================================================================
# Voraussetzungen prüfen
# =============================================================================
check_proxmox() {
  if ! command -v pveversion &>/dev/null; then
    error "Dieses Script muss auf einem Proxmox VE Host ausgeführt werden!"
  fi
  success "Proxmox erkannt: $(pveversion | head -1)"
}

# =============================================================================
# Nächste freie CT-ID finden
# =============================================================================
find_ct_id() {
  CT_ID=$(pvesh get /cluster/nextid)
  info "Verwende Container-ID: ${CT_ID}"
}

# =============================================================================
# Debian Template suchen (auf Proxmox vorinstalliert)
# =============================================================================
download_template() {
  step "Suche Debian Template..."

  # Zuerst nach Debian 12 suchen, dann 11 als Fallback
  TEMPLATE=$(pveam list ${TEMPLATE_STORAGE} 2>/dev/null | grep "debian-12-standard" | awk '{print $1}' | head -1)

  if [ -z "$TEMPLATE" ]; then
    TEMPLATE=$(pveam list ${TEMPLATE_STORAGE} 2>/dev/null | grep "debian-11-standard" | awk '{print $1}' | head -1)
  fi

  if [ -z "$TEMPLATE" ]; then
    info "Kein Debian Template lokal gefunden, lade Debian 12 herunter..."
    pveam update 2>/dev/null || true
    TEMPLATE_NAME=$(pveam available --section system 2>/dev/null | grep "debian-12-standard" | awk '{print $2}' | head -1)
    if [ -z "$TEMPLATE_NAME" ]; then
      error "Kein Debian Template verfuegbar. Bitte manuell unter Proxmox > local > CT Templates herunterladen."
    fi
    pveam download ${TEMPLATE_STORAGE} ${TEMPLATE_NAME}
    TEMPLATE="${TEMPLATE_STORAGE}:vztmpl/${TEMPLATE_NAME}"
    success "Debian Template heruntergeladen."
  else
    success "Debian Template gefunden: ${TEMPLATE}"
  fi
}

# =============================================================================
# LXC Container erstellen
# =============================================================================
create_container() {
  step "Erstelle LXC Container ${CT_ID}..."

  # Netzwerk-String zusammenbauen
  if [ "${CT_IP}" = "dhcp" ]; then
    NET_CONFIG="name=eth0,bridge=${CT_BRIDGE},ip=dhcp"
  else
    NET_CONFIG="name=eth0,bridge=${CT_BRIDGE},ip=${CT_IP},gw=${CT_GW}"
  fi

  pct create ${CT_ID} ${TEMPLATE} \
    --hostname ${CT_HOSTNAME} \
    --memory ${CT_MEMORY} \
    --swap ${CT_SWAP} \
    --rootfs ${ROOTFS_STORAGE}:${CT_DISK} \
    --cores ${CT_CORES} \
    --net0 "${NET_CONFIG}" \
    --unprivileged 1 \
    --features nesting=1 \
    --start 1 \
    --onboot 1

  success "Container erstellt und gestartet."
  sleep 3  # kurz warten bis der Container hochgefahren ist
}

# =============================================================================
# Software im Container installieren
# =============================================================================
install_in_container() {
  step "Installiere Abhängigkeiten im Container..."

  pct exec ${CT_ID} -- bash -c "
    set -e
    export DEBIAN_FRONTEND=noninteractive

    echo '--- APT Update ---'
    apt-get update -qq

    echo '--- Installiere Python3, pip, ffmpeg, unzip ---'
    apt-get install -y -qq python3 python3-pip ffmpeg unzip curl

    echo '--- Erstelle Bot-Verzeichnis ---'
    mkdir -p /opt/discord-bot/sounds

    echo '--- Lade Bot-Dateien von GitHub ---'
    cd /opt/discord-bot
    curl -fsSL ${GITHUB_RAW}/bot.py        -o bot.py
    curl -fsSL ${GITHUB_RAW}/webui.py      -o webui.py
    curl -fsSL ${GITHUB_RAW}/start.py      -o start.py
    curl -fsSL ${GITHUB_RAW}/requirements.txt -o requirements.txt

    echo '--- Lade Sound-Dateien von GitHub ---'
    curl -fsSL "${GITHUB_RAW}/sounds/gnome-woo-reverb.mp3" -o sounds/gnome-woo-reverb.mp3

    echo '--- Installiere Python-Pakete ---'
    pip3 install -q -r requirements.txt

    echo '--- Erstelle Standard-Config ---'
    cat > /opt/discord-bot/config.json << 'CONFIGEOF'
{
  \"token\": \"\",
  \"voice_channel_id\": 0,
  \"min_interval\": 60,
  \"max_interval\": 120,
  \"sounds_folder\": \"sounds\",
  \"enabled\": false
}
CONFIGEOF

    echo '--- Richte systemd Service ein ---'
    cat > /etc/systemd/system/jumpscare-bot.service << 'SERVICEEOF'
[Unit]
Description=Jumpscare Discord Bot
After=network.target

[Service]
WorkingDirectory=/opt/discord-bot
ExecStart=/usr/bin/python3 start.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
SERVICEEOF

    systemctl daemon-reload
    systemctl enable jumpscare-bot
    systemctl start jumpscare-bot

    echo 'SETUP_DONE'
  "
}

# =============================================================================
# IP-Adresse des Containers ermitteln
# =============================================================================
get_container_ip() {
  sleep 2
  CONTAINER_IP=$(pct exec ${CT_ID} -- bash -c "ip -4 addr show eth0 | grep -oP '(?<=inet\s)\d+(\.\d+){3}'" 2>/dev/null || echo "unbekannt")
}

# =============================================================================
# Abschluss
# =============================================================================
print_summary() {
  echo ""
  echo -e "${GREEN}${BOLD}╔══════════════════════════════════════════════════╗${NC}"
  echo -e "${GREEN}${BOLD}║           ✅  Installation abgeschlossen!        ║${NC}"
  echo -e "${GREEN}${BOLD}╚══════════════════════════════════════════════════╝${NC}"
  echo ""
  echo -e "  ${BOLD}Container-ID:${NC}  ${CT_ID}"
  echo -e "  ${BOLD}Container-IP:${NC}  ${CONTAINER_IP}"
  echo -e "  ${BOLD}Web-UI:${NC}        ${CYAN}http://${CONTAINER_IP}:5000${NC}"
  echo ""
  echo -e "  ${YELLOW}Nächste Schritte:${NC}"
  echo -e "  1. Web-UI öffnen: ${CYAN}http://${CONTAINER_IP}:5000${NC}"
  echo -e "  2. Bot-Token eintragen"
  echo -e "  3. Voice Channel ID eintragen"
  echo -e "  4. Sounds hochladen nach: ${BOLD}/opt/discord-bot/sounds/${NC}"
  echo -e "     ${CYAN}scp dein-sound.mp3 root@${CONTAINER_IP}:/opt/discord-bot/sounds/${NC}"
  echo -e "  5. Bot aktivieren & speichern – fertig!"
  echo ""
}

# =============================================================================
# Hauptprogramm
# =============================================================================
header
check_proxmox
find_ct_id
download_template
create_container
install_in_container
get_container_ip
print_summary
