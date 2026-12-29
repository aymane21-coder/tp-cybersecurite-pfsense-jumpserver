# 🔐 TP 2 — Administration et sécurisation des accès avec JumpServer (PAM)

> **Master 2 Cybersécurité** — Déploiement de **JumpServer v5.3.0-ce** sous Docker (`192.168.10.10`), configuration de la politique pare-feu **pfSense (Section 4.3)**, et réalisation des **TP1 à TP6** (Actif `DMZ-WEB-01`, 3 comptes Linux, 3 profils & groupes, RBAC, Command Filter `BLOCK-TECHNICIEN` et MFA TOTP).

[← Retour au sommaire global](../README.md)

---

## 1. Architecture & Installation Docker / JumpServer

| Serveur | Réseau VMware | Adresse IP | Passerelle | Rôle |
| :--- | :--- | :--- | :--- | :--- |
| **JUMPSERVER** | `VMnet1` (`SOC`) | `192.168.10.10/26` | `192.168.10.1` | Bastion PAM Docker (`JumpServer v5.3.0-ce`) |
| **DMZ-WEB-01** | `VMnet3` (`DMZ`) | `192.168.20.5/28` | `192.168.20.1` | Serveur Web cible (Ubuntu + Nginx + SSH) |

- Conteneurs vérifiés (`docker ps` — tous **`Up (healthy)`**) : `jms_core`, `jms_web` (`80`/`443`), `jms_koko` (`2222`), `jms_postgresql`, `jms_redis`, `jms_ansible_executor`.
- Paramètre `DOMAINS` configuré dans `/opt/jumpserver/config/config.txt` puis redémarrage via `./jmsctl.sh restart`.
- Mot de passe initial `admin` (`ChangeMe`) remplacé dès la première configuration *(masqué dans ce dépôt)*.

![Page de connexion JumpServer](./images/js_01_login.png)

---

## 2. Politique pare-feu pfSense (Section 4.3)

| Source | Destination | Port | Action | Règle pfSense |
| :--- | :--- | :-: | :-: | :--- |
| `USERS` (`192.168.50.0/24`) | `JumpServer` (`192.168.10.10`) | `443` / `80` | ✅ Pass | `JS-ALLOW-USERS-TO-JUMPSERVER-HTTPS/HTTP` |
| `USERS` (`192.168.50.0/24`) | `DMZ` (`192.168.20.0/28`) | `22` (SSH) | ❌ Block (log) | `JS-BLOCK-USERS-TO-DMZ-SSH` |
| `JumpServer` (`192.168.10.10`) | `DMZ-WEB-01` (`192.168.20.5`) | `22` (SSH) | ✅ Pass | `JS-ALLOW-JUMPSERVER-TO-DMZ-SSH` |
| `JumpServer` (`192.168.10.10`) | `Any` | `53` / `123` | ✅ Pass | `JS-ALLOW-JUMPSERVER-DNS` / `NTP` |
| `DMZ` (`192.168.20.0/28`) | `USERS` (`192.168.50.0/24`) | Tous | ❌ Block (log) | `JS-BLOCK-DMZ-TO-USERS` |

| Règles pfSense `USERS` | Règles pfSense `SOC` |
| :---: | :---: |
| ![pfSense USERS](./images/js_09_pfsense_users_rules.png) | ![pfSense SOC](./images/js_10_pfsense_soc_rules.png) |

![pfSense DMZ](./images/js_11_pfsense_dmz_rules.png)

---

## 3. TP1 & TP2 — Actif `DMZ-WEB-01` & 3 comptes Linux

- Nœud **`/DEFAULT/DMZ`** et actif **`DMZ-WEB-01`** (`192.168.20.5`, Linux, SSH/22) créés dans JumpServer.
- Sur `DMZ-WEB-01` (Nginx actif), création des 3 comptes Linux :
  - `adminsys` : membre du groupe `sysadmins` (`%sysadmins ALL=(ALL:ALL) ALL` dans `/etc/sudoers.d/sysadmins`).
  - `operateur` : compte non privilégié (`n'est pas dans le fichier sudoers`).
  - `technicien` : compte non privilégié (`n'est pas dans le fichier sudoers`).

| Actif `DMZ-WEB-01` (TP1) | Comptes SSH dans le coffre JumpServer (TP2) |
| :---: | :---: |
| ![Assets DMZ](./images/js_02_assets_dmz.png) | ![Accounts DMZ](./images/js_03_accounts_dmz.png) |

### Validation réelle SSH & `sudo` depuis `JumpServer` (`192.168.10.10 → 192.168.20.5`)

```text
TEST 1 (adminsys)   : nginx active | sudo systemctl restart nginx -> SUDO_RESTART_NGINX=OK
TEST 2 (operateur)  : free -m OK   | nginx active | sudo -> operateur n'est pas dans le fichier sudoers.
TEST 3 (technicien) : df -h / OK   | uptime OK    | sudo useradd -> technicien n'est pas dans le fichier sudoers.
```

---

## 4. TP3 — Utilisateurs et Groupes JumpServer

| Utilisateur | Nom | Groupe JumpServer | E-mail |
| :--- | :--- | :--- | :--- |
| `admin.m2` | Administrateur | `G_ADMIN` | `admin.m2@lab-m2.local` |
| `operateur.m2` | Opérateur | `G_OPERATEUR` | `operateur.m2@lab-m2.local` |
| `technicien.m2` | Technicien | `G_TECHNICIEN` | `technicien.m2@lab-m2.local` |

| Utilisateurs JumpServer | Groupes JumpServer |
| :---: | :---: |
| ![Users](./images/js_04_users.png) | ![User Groups](./images/js_05_user_groups.png) |

---

## 5. TP4 — Autorisations RBAC (`Asset Permissions`)

| Autorisation | Groupe | Actif | Compte SSH | Connect | File Transfer | Clipboard | Share |
| :--- | :--- | :--- | :--- | :-: | :-: | :-: | :-: |
| **ADMIN-DMZ** | `G_ADMIN` | `DMZ-WEB-01` | `adminsys` | ✅ | ✅ | ✅ | ❌ |
| **OPERATEUR-DMZ** | `G_OPERATEUR` | `DMZ-WEB-01` | `operateur` | ✅ | ❌ | ❌ | ❌ |
| **TECHNICIEN-DMZ** | `G_TECHNICIEN` | `DMZ-WEB-01` | `technicien` | ✅ | ❌ | ❌ | ❌ |

![Permissions RBAC](./images/js_06_permissions_rbac.png)

---

## 6. TP5 & TP6 — Filtre de commandes (`BLOCK-TECHNICIEN`) & MFA TOTP

- **TP5 (`BLOCK-TECHNICIEN`)** : groupe `CMD-INTERDITES-TECHNICIEN` (`reboot`, `shutdown`, `poweroff`, `useradd`, `userdel`, `passwd`, `systemctl restart`, `rm -rf`, `sudo reboot/useradd/passwd`) bloqué avec action **`Reject`** pour `G_TECHNICIEN` / `technicien` sur `DMZ-WEB-01` (en complément des restrictions `sudo` Linux).
- **TP6 (MFA)** : **MFA virtuelle (OTP / Google Authenticator)** et **E-mail** autorisées, `OTP issuer = JumpServer`, fenêtre de tolérance `2`.

| ACL de filtre de commandes (`BLOCK-TECHNICIEN`) | Paramètres de sécurité & MFA (Virtual MFA OTP) |
| :---: | :---: |
| ![Command Filter](./images/js_07_command_filter.png) | ![Security MFA](./images/js_08_security_mfa.png) |
