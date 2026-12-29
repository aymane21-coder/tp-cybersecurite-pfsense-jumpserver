#!/usr/bin/env bash
# ==============================================================================
# Provisioning reproductible de la VM DMZ-WEB-01 (Ubuntu Server / Desktop)
# IP : 192.168.20.5/28 (VMnet3 - DMZ) | Passerelle : 192.168.20.1 (ou VIP .3)
#
# Usage :
#   export ADMINSYS_PASS="VotreMotDePasseAdmin"
#   export OPERATEUR_PASS="VotreMotDePasseOperateur"
#   export TECHNICIEN_PASS="VotreMotDePasseTechnicien"
#   sudo -E bash scripts/setup_dmz_web01.sh
# ==============================================================================
set -euo pipefail

: "${ADMINSYS_PASS:?Définissez ADMINSYS_PASS avant d exécuter ce script}"
: "${OPERATEUR_PASS:?Définissez OPERATEUR_PASS avant d exécuter ce script}"
: "${TECHNICIEN_PASS:?Définissez TECHNICIEN_PASS avant d exécuter ce script}"

echo "=== 1. Hostname & Netplan (192.168.20.5/28) ==="
hostnamectl set-hostname DMZ-WEB-01

IFACE=$(ip -o -4 route show to default | awk '{print $5}' | head -n 1 || true)
IFACE="${IFACE:-ens33}"
echo "Interface détectée : ${IFACE}"

mkdir -p /etc/netplan/backup
mv /etc/netplan/*.yaml /etc/netplan/backup/ 2>/dev/null || true

cat <<EOF > /etc/netplan/01-dmz-web-01.yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    ${IFACE}:
      dhcp4: false
      addresses:
        - 192.168.20.5/28
      routes:
        - to: default
          via: 192.168.20.1
      nameservers:
        addresses:
          - 1.1.1.1
          - 8.8.8.8
EOF
chmod 600 /etc/netplan/01-dmz-web-01.yaml
netplan apply || true

echo "=== 2. Installation Nginx, OpenSSH et outils ==="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq nginx openssh-server curl wget vim git ca-certificates
systemctl enable --now nginx ssh

echo "=== 3. Création des 3 comptes Linux (TP 2) ==="
for u in adminsys operateur technicien; do
  if ! id "$u" >/dev/null 2>&1; then
    useradd -m -s /bin/bash "$u"
  fi
done

echo "adminsys:${ADMINSYS_PASS}" | chpasswd
echo "operateur:${OPERATEUR_PASS}" | chpasswd
echo "technicien:${TECHNICIEN_PASS}" | chpasswd

groupadd -f sysadmins
usermod -aG sysadmins adminsys
gpasswd -d operateur sudo 2>/dev/null || true
gpasswd -d operateur sysadmins 2>/dev/null || true
gpasswd -d technicien sudo 2>/dev/null || true
gpasswd -d technicien sysadmins 2>/dev/null || true

echo "%sysadmins ALL=(ALL:ALL) ALL" > /etc/sudoers.d/sysadmins
chmod 440 /etc/sudoers.d/sysadmins
visudo -cf /etc/sudoers.d/sysadmins

sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config
systemctl restart ssh

echo "=== 4. Vérification ==="
hostname
ip -br a
id adminsys
id operateur
id technicien
systemctl is-active nginx
