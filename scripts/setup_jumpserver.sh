#!/usr/bin/env bash
# ==============================================================================
# Provisioning reproductible de la VM JumpServer (Ubuntu, 4 vCPU, 6 Go RAM)
# IP : 192.168.10.10/26 (VMnet1 - SOC) | Passerelle : 192.168.10.1 (ou VIP .3)
#
# Usage :
#   sudo bash scripts/setup_jumpserver.sh
# ==============================================================================
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

echo "=== 1. Hostname & Netplan (192.168.10.10/26) ==="
hostnamectl set-hostname JumpServer

IFACE=$(ip -o -4 route show to default | awk '{print $5}' | head -n 1 || true)
IFACE="${IFACE:-ens33}"

mkdir -p /etc/netplan/backup
mv /etc/netplan/*.yaml /etc/netplan/backup/ 2>/dev/null || true

cat <<EOF > /etc/netplan/01-jumpserver.yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    ${IFACE}:
      dhcp4: false
      addresses:
        - 192.168.10.10/26
      routes:
        - to: default
          via: 192.168.10.1
      nameservers:
        addresses:
          - 1.1.1.1
          - 8.8.8.8
EOF
chmod 600 /etc/netplan/01-jumpserver.yaml
netplan apply || true

echo "=== 2. Installation Docker & outils ==="
apt-get update -qq
apt-get install -y -qq curl wget vim git ca-certificates docker.io docker-compose-v2
systemctl enable --now docker
docker --version
docker compose version

echo "=== 3. Installation JumpServer CE dans /opt ==="
cd /opt
curl -sSL https://github.com/jumpserver/jumpserver/releases/latest/download/quick_start.sh -o /tmp/quick_start.sh
chmod +x /tmp/quick_start.sh
bash /tmp/quick_start.sh < /dev/null

echo "=== 4. Configuration DOMAINS dans /opt/jumpserver/config/config.txt ==="
CFG="/opt/jumpserver/config/config.txt"
DOMAINS_VALUE="${JUMPSERVER_DOMAINS:-192.168.10.10,192.168.10.10:443}"
if [ -f "$CFG" ]; then
  if grep -q '^#*DOMAINS=' "$CFG"; then
    sed -i "s|^#*DOMAINS=.*|DOMAINS=${DOMAINS_VALUE}|" "$CFG"
  else
    echo "DOMAINS=${DOMAINS_VALUE}" >> "$CFG"
  fi
fi

echo "=== 5. Redémarrage & vérification des conteneurs ==="
INST_DIR=$(ls -d /opt/jumpserver-installer-* 2>/dev/null | tail -n 1)
cd "$INST_DIR"
./jmsctl.sh restart < /dev/null
sleep 15
./jmsctl.sh status
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
