# 🛡️ Rapports de TP — Master 2 Cybersécurité (pfSense, Suricata HA & JumpServer PAM)

Ce dépôt rassemble les **3 comptes rendus complets** du projet d'infrastructure sécurisée réalisé sous **VMware Workstation**, illustrés par **39 captures d'écran réelles** issues du laboratoire (tous les secrets et mots de passe sont masqués conformément aux bonnes pratiques de sécurité).

---

## 📑 Sommaire des 3 Travaux Pratiques

| # | Travail Pratique | Périmètre technique | Statut |
| :-: | :--- | :--- | :-: |
| **1** | **[TP 1 — pfSense, Suricata IDS & Haute Disponibilité](./tp1-pfsense-suricata-ha/README.md)** | 8 interfaces (`WAN` + `VMnet1..7`), **Suricata 6.0.4** (11 549 signatures ETOpen), clonage `pfSense2`, **pfsync**, **XMLRPC HTTPS**, **6 VIP CARP** (`VHID 10..60`), test de basculement `MASTER ↔ BACKUP`, questions 50–55. | ✅ 11/11 |
| **2** | **[TP 2 — JumpServer PAM : Installation, RBAC, Command Filter & MFA](./tp2-jumpserver-installation-rbac/README.md)** | Déploiement **JumpServer v5.3.0-ce** sous Docker (`192.168.10.10`), serveur cible **DMZ-WEB-01** (`192.168.20.5`), politique pare-feu pfSense (Section 4.3), 3 comptes Linux (`adminsys`, `operateur`, `technicien`), 3 profils & groupes, autorisations **RBAC**, ACL **`BLOCK-TECHNICIEN`**, **MFA TOTP**. | ✅ 6/6 |
| **3** | **[TP 3 — JumpServer PAM Avancé : Comptes, Secrets, Applications & Audit](./tp3-jumpserver-pam-comptes-secrets-audit/README.md)** | Désactivation isolation Docker Ansible, découverte **`DISCOVERY-DMZ-01`**, envoi **`ENVOI-TEST-DMZ`** (`pamtest`), chiffrement & sauvegarde **`BACKUP-ADMIN-DMZ-01`** (mot de passe divisé, 2 destinataires), application **`ROUNDCUBE-DMZ`**, session SSH enregistrée via **Koko**, audit & questions 52–58. | ✅ 12/12 |

---

## 🌐 Architecture globale du laboratoire

```mermaid
flowchart TB
    WAN["WAN / Internet (NAT VMnet8 — 192.168.195.0/24)"]
    PFS1["pfSense1 (MASTER - Skew 0)<br/>WAN: 192.168.195.132"]
    PFS2["pfSense2 (BACKUP - Skew 100)<br/>WAN: 192.168.195.133"]

    WAN --- PFS1 & PFS2
    PFS1 <==>|"VMnet5 SYNC (172.16.1.2 ↔ .3)<br/>pfsync + XMLRPC HTTPS"| PFS2

    SOC["VMnet1 — SOC (192.168.10.0/26)<br/>VIP CARP .3 (VHID 10)"]
    DMZ["VMnet3 — DMZ + Suricata IDS (192.168.20.0/28)<br/>VIP CARP .3 (VHID 30)"]
    USERS["VMnet6 — USERS (192.168.50.0/24)<br/>VIP CARP .3 (VHID 50)"]
    OTHER["LANDOCKER (.60.0/28) • ACTIVEDIR (.30.0/26) • HONEYPOT (.40.0/28)"]

    PFS1 & PFS2 --- SOC & DMZ & USERS & OTHER

    JS["JUMPSERVER v5.3.0-ce (Docker)<br/>192.168.10.10 (SOC)<br/>Bastion PAM + Koko SSH (2222)"]
    WEB["DMZ-WEB-01 (Ubuntu + Nginx)<br/>192.168.20.5 (DMZ)<br/>adminsys • operateur • technicien • pamtest"]

    SOC --- JS
    DMZ --- WEB
    JS -.->|"SSH autorisé (TCP 22)<br/>via pfSense"| WEB
```

---

## 🛠️ Reproduire le laboratoire (`configs/` & `scripts/`)

Les images disques `.vmdk` dépassant les limites GitHub, toute la configuration du lab est fournie de façon **légère, reproductible et anonymisée** :

- **[Guide de reproduction pas à pas](./configs/README.md)** (réseaux VMware `VMnet1..7`, import pfSense et exécution des scripts)
- **Configs pfSense anonymisées** : [`pfsense1-config.anonymized.xml`](./configs/pfsense1-config.anonymized.xml) & [`pfsense2-config.anonymized.xml`](./configs/pfsense2-config.anonymized.xml)
- **Config JumpServer exemple** : [`jumpserver-config.example.txt`](./configs/jumpserver-config.example.txt)
- **Scripts de provisioning** :
  - [`scripts/setup_dmz_web01.sh`](./scripts/setup_dmz_web01.sh) — Déploiement `DMZ-WEB-01` (Netplan, Nginx, comptes Linux & sudoers)
  - [`scripts/setup_jumpserver.sh`](./scripts/setup_jumpserver.sh) — Déploiement `JumpServer` (Netplan, Docker, JumpServer CE)
  - [`scripts/configure_jumpserver_pam.py`](./scripts/configure_jumpserver_pam.py) — Configuration complète TP 2 & TP 3 (Actifs, RBAC, Command Filter, MFA, Discovery, Push, Backup, App Web)

---

## 🗂️ Structure du dépôt

```text
.
├── README.md
├── configs/
│   ├── README.md
│   ├── pfsense1-config.anonymized.xml
│   ├── pfsense2-config.anonymized.xml
│   └── jumpserver-config.example.txt
├── scripts/
│   ├── setup_dmz_web01.sh
│   ├── setup_jumpserver.sh
│   └── configure_jumpserver_pam.py
├── tp1-pfsense-suricata-ha/
│   ├── README.md
│   └── images/ (15 captures WebGUI pfSense1 & pfSense2)
├── tp2-jumpserver-installation-rbac/
│   ├── README.md
│   └── images/ (11 captures JumpServer & règles pfSense 4.3)
└── tp3-jumpserver-pam-comptes-secrets-audit/
    ├── README.md
    └── images/ (13 captures C01 à C12b)
```
