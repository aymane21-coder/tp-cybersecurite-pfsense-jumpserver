# 🛠️ Guide de reproduction du Lab (Configs & Scripts)

Ce dossier contient les **configurations anonymisées** et les **scripts de provisioning** permettant de reconstruire l'ensemble du lab (TP 1, TP 2 et TP 3) sans avoir à télécharger des dizaines de Go d'images disques `.vmdk`.

> **Sécurité :** Tous les mots de passe, hash bcrypt, clés privées et certificats ont été remplacés par des placeholders (`REDACTED_*` / `<CHANGE_ME>` / variables d'environnement).

---

## 1. Prérequis VMware Workstation (`Virtual Network Editor`)

Créez 7 réseaux **Host-Only** (sans DHCP VMware) en plus de `VMnet8 (NAT)` :

| VMnet | Segment | Sous-réseau |
| :--- | :--- | :--- |
| `VMnet8` | `WAN` (NAT) | DHCP VMware |
| `VMnet1` | `SOC` | `192.168.10.0/26` |
| `VMnet2` | `LANDOCKER` | `192.168.60.0/28` |
| `VMnet3` | `DMZ` | `192.168.20.0/28` |
| `VMnet4` | `ACTIVEDIR` | `192.168.30.0/26` |
| `VMnet5` | `SYNC` | `172.16.1.0/24` |
| `VMnet6` | `USERS` | `192.168.50.0/24` |
| `VMnet7` | `HONEYPOT` | `192.168.40.0/28` |

---

## 2. Restaurer `pfSense1` et `pfSense2` (TP 1)

1. Installez **pfSense 2.6.0-RELEASE** sur deux VMs avec 8 cartes `e1000` (`em0` = NAT, `em1..em7` = `VMnet1..VMnet7`).
2. Sur `pfSense1`, importez [`pfsense1-config.anonymized.xml`](./pfsense1-config.anonymized.xml) via **Diagnostics → Backup & Restore → Restore Backup**.
3. Sur `pfSense2`, importez [`pfsense2-config.anonymized.xml`](./pfsense2-config.anonymized.xml).
4. Redéfinissez les mots de passe (`admin`, CARP VIP, XMLRPC) et installez le paquet **Suricata** via **System → Package Manager**.

---

## 3. Déployer `DMZ-WEB-01` (TP 2)

Sur une VM Ubuntu attachée à **`VMnet3 (DMZ)`** :

```bash
export ADMINSYS_PASS="VotreMotDePasseAdmin"
export OPERATEUR_PASS="VotreMotDePasseOperateur"
export TECHNICIEN_PASS="VotreMotDePasseTechnicien"
sudo -E bash scripts/setup_dmz_web01.sh
```

---

## 4. Déployer et configurer `JumpServer` (TP 2 & TP 3)

Sur une VM Ubuntu (4 vCPU, 6 Go RAM) attachée à **`VMnet1 (SOC)`** :

```bash
sudo bash scripts/setup_jumpserver.sh
```

Puis appliquez automatiquement toute la configuration RBAC, Command Filter, MFA, Découverte, Envoi, Sauvegarde et Application Web (`ROUNDCUBE-DMZ`) :

```bash
docker exec -i \
  -e JMS_ADMIN_PASS="VotreMdpAdminJumpServer" \
  -e ADMINSYS_PASS="VotreMotDePasseAdmin" \
  -e OPERATEUR_PASS="VotreMotDePasseOperateur" \
  -e TECHNICIEN_PASS="VotreMotDePasseTechnicien" \
  -e ADMIN_M2_PASS="VotreMdpAdminM2" \
  -e OPER_M2_PASS="VotreMdpOperM2" \
  -e TECH_M2_PASS="VotreMdpTechM2" \
  -e PAMTEST_PASS="VotreMdpPamTest" \
  -e ROUNDCUBE_PASS="VotreMdpRoundcube" \
  -e VAULT_ENC_KEY="VotreCleChiffrement" \
  jms_core python /opt/jumpserver/apps/manage.py shell < scripts/configure_jumpserver_pam.py
```

Référence de configuration JumpServer : [`jumpserver-config.example.txt`](./jumpserver-config.example.txt).
