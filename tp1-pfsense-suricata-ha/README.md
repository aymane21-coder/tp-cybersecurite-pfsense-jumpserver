# 🛡️ TP 1 — Déploiement de pfSense, Suricata IDS & Haute Disponibilité sous VMware Workstation

> **Master 2 Cybersécurité** — Infrastructure redondante **pfSense1 (MASTER)** & **pfSense2 (BACKUP)** avec 8 interfaces VMware, **Suricata 6.0.4 IDS** (11 549 signatures ETOpen), **pfsync**, **XMLRPC HTTPS** et **6 VIP CARP**.

[← Retour au sommaire global](../README.md)

---

## 1. Architecture & Plan d'adressage complet

Chaque nœud dispose de **8 cartes réseau Intel `e1000`** (`em0` à `em7`), vérifiées individuellement par adresse MAC (`00:0c:29:1e:37:xx` sur `pfSense1`, `00:0c:29:67:44:xx` sur `pfSense2`).

| Interface | Nom logique | Réseau VMware | pfSense1 (MASTER) | pfSense2 (BACKUP) | VIP CARP | VHID | Passerelle / DHCP |
| :--- | :--- | :--- | :--- | :--- | :--- | :-: | :--- |
| `em0` | **WAN** | NAT (`VMnet8`) | `192.168.195.132/24` | `192.168.195.133/24` | *Aucune* | — | DHCP NAT (`.2`) |
| `em1` | **SOC** | `VMnet1` (Host-only) | `192.168.10.1/26` | `192.168.10.2/26` | `192.168.10.3/26` | `10` | GW `.3` • DHCP `.20–.50` |
| `em2` | **LANDOCKER** | `VMnet2` (Host-only) | `192.168.60.1/28` | `192.168.60.2/28` | `192.168.60.3/28` | `20` | GW `192.168.60.3` |
| `em3` | **DMZ (IDS)** | `VMnet3` (Host-only) | `192.168.20.1/28` | `192.168.20.2/28` | `192.168.20.3/28` | `30` | GW `.3` • DHCP `.6–.14` |
| `em4` | **ACTIVEDIR** | `VMnet4` (Host-only) | `192.168.30.1/26` | `192.168.30.2/26` | `192.168.30.3/26` | `40` | GW `192.168.30.3` |
| `em5` | **SYNC** | `VMnet5` (Host-only) | `172.16.1.2/24` | `172.16.1.3/24` | *Aucune* | — | *Aucune passerelle* |
| `em6` | **USERS** | `VMnet6` (Host-only) | `192.168.50.1/24` | `192.168.50.2/24` | `192.168.50.3/24` | `50` | GW `.3` • DHCP `.20–.100` |
| `em7` | **HONEYPOT** | `VMnet7` (Host-only) | `192.168.40.1/28` | `192.168.40.2/28` | `192.168.40.3/28` | `60` | GW `192.168.40.3` |

> **Note technique :** L'image locale `pfSense 2.6.0-RELEASE` (FreeBSD 12.3) pointait vers les dépôts `v2_7_0` (erreur `FBSD_1.7 required by /usr/local/sbin/pkg`). Le dépôt a été réaligné sur `pfSense-repo-previous.conf` (`v2_6_0`), `pkg 1.17.5` restauré, et `pfSense-pkg-suricata 6.0.4_1` installé proprement.

### Tableau de bord `pfSense1`

![Tableau de bord pfSense1](./images/00_pfsense1_dashboard.png)

---

## 2. Vérification des 8 interfaces (`pfSense1` & `pfSense2`)

| `pfSense1` (MASTER — `.1` & `SYNC 172.16.1.2`) | `pfSense2` (BACKUP — `.2` & `SYNC 172.16.1.3`) |
| :---: | :---: |
| ![Interfaces pfSense1](./images/01_pfsense1_interfaces.png) | ![Interfaces pfSense2](./images/07_pfsense2_interfaces.png) |

---

## 3. Détection d'intrusion — Suricata 6.0.4 IDS

- **71 fichiers** *Emerging Threats Open (ETOpen)* téléchargés, **11 549 signatures chargées** (`0 rules failed`) sur `DMZ (em3)` en mode **IDS** (`Blocking Mode = DISABLED`).
- Validation objective par signatures de test autorisées (`SID 9000001` ICMP et `SID 9000002` HTTP User-Agent `TP-M2-SURICATA-TEST`) sur **pfSense1** et sur **pfSense2** après basculement.

![Suricata Interfaces pfSense1](./images/02_pfsense1_suricata_interfaces.png)

| Alertes Suricata sur `pfSense1` (`DMZ em3`) | Alertes Suricata sur `pfSense2` après basculement (Contrôle n°11) |
| :---: | :---: |
| ![Suricata Alerts pfSense1](./images/03_pfsense1_suricata_alerts.png) | ![Suricata Alerts pfSense2](./images/11_pfsense2_suricata_alerts.png) |

---

## 4. Haute Disponibilité — Règles SYNC, pfsync & XMLRPC

- **Règles dédiées sur `SYNC` (`em5`, `172.16.1.0/24`)** : autorisation explicite `pfsync`, `XMLRPC HTTP/HTTPS` et `ICMP`.
- **Ping bidirectionnel SYNC** : `172.16.1.2 ↔ 172.16.1.3` → **3/3 reçus, 0.0% perte** (~1 ms).
- **XMLRPC** validé par création de la règle `TEST-XMLRPC-HA` sur `SOC (pfSense1)`, répliquée automatiquement sur `pfSense2`, puis supprimée.

![Firewall Rules SYNC](./images/04b_pfsense1_sync_rules.png)

![High Availability Sync](./images/04_pfsense1_hasync.png)

| Table d'états `Diagnostics > States` (`pfSense1`) | Table d'états répliquée `pfsync` (`pfSense2`) |
| :---: | :---: |
| ![States pfSense1](./images/09a_pfsense1_pfsync_states.png) | ![States pfSense2](./images/09_pfsense2_pfsync_states.png) |

---

## 5. VIP CARP & Test de basculement `MASTER ↔ BACKUP`

![Firewall Virtual IPs](./images/05_pfsense1_vips.png)

### État nominal au repos (`pfSense1` MASTER / `pfSense2` BACKUP)

| `pfSense1` — 6/6 VIP `MASTER` (`advskew 0`) | `pfSense2` — 6/6 VIP `BACKUP` (`advskew 100`) |
| :---: | :---: |
| ![pfSense1 MASTER](./images/06_pfsense1_carp_master.png) | ![pfSense2 BACKUP](./images/08_pfsense2_carp_backup.png) |

### Pendant la simulation de panne (*Persistent CARP Maintenance Mode* sur `pfSense1`)

| `pfSense1` en maintenance — 6/6 VIP `BACKUP` (`advskew 254`) | `pfSense2` promu — 6/6 VIP `MASTER` (0% perte sur `192.168.20.3`) |
| :---: | :---: |
| ![pfSense1 Maintenance](./images/10a_pfsense1_carp_maint_backup.png) | ![pfSense2 Failover MASTER](./images/10_pfsense2_carp_failover_master.png) |

---

## 6. Tableau de validation complété (Section 15)

| N° | Contrôle | Résultat attendu | Résultat observé |
| :-: | :--- | :--- | :--- |
| **1** | Réseaux VMware | Chaque carte reliée au VMnet prévu | ✅ 8 cartes `e1000` (`em0` NAT + `em1..em7` sur `VMnet1..VMnet7`) vérifiées par MAC. |
| **2** | WAN pfSense1 | Adresse obtenue et connectivité amont | ✅ `192.168.195.132/24` DHCP NAT ; `ping 8.8.8.8` (0% perte) & DNS `google.com` OK. |
| **3** | Adresses des interfaces | Adresses et préfixes conformes au plan | ✅ Tous les sous-réseaux conformes, aucune passerelle sur `SYNC`. |
| **4** | Suricata sur pfSense1 | Service actif, interface surveillée, règles chargées | ✅ Suricata `6.0.4` IDS sur `DMZ (em3)`, 71 fichiers ETOpen, **11 549 signatures**, alertes `9000001`/`9000002`. |
| **5** | Clonage pfSense2 | Hostname et adresses propres ; pas de doublon IP | ✅ Clone complet `pfSense2.home.arpa`, nouvelles MAC, internes en `.2`, `SYNC 172.16.1.3/24`. |
| **6** | Connectivité SYNC | Ping dans les deux sens | ✅ `172.16.1.2 ↔ 172.16.1.3` : 3/3 reçus, 0% perte dans les deux sens. |
| **7** | pfsync | État de connexion visible sur le secondaire | ✅ `pfsync0` actif (`syncok: 1`), sessions TCP/ICMP visibles en temps réel sur `pfSense2`. |
| **8** | XMLRPC | Règle de test répliquée si catégorie activée | ✅ Règle `TEST-XMLRPC-HA` répliquée dans `config.xml` de `pfSense2`, puis supprimée. |
| **9** | CARP au repos | `pfSense1` MASTER et `pfSense2` BACKUP | ✅ 6/6 VIP (`VHID 10..60`) en `MASTER` sur `pfSense1` et `BACKUP` sur `pfSense2`. |
| **10** | Basculement | `pfSense2` devient MASTER et le trafic reprend | ✅ Basculement `pfSense2` en `MASTER` (~1 s), ping `192.168.20.3` OK (0% perte), puis retour nominal. |
| **11** | Suricata après basculement | État et alertes contrôlés sur le nœud actif | ✅ Suricata actif sur `pfSense2 (em3)`, nouvelles alertes enregistrées dans `alerts.log`. |

---

## 7. Réponses aux questions du compte rendu (Section 16)

- **50. Pourquoi réserver un réseau distinct à SYNC ?**
  - *Sécurité* : `pfsync` n'est pas chiffré nativement et `XMLRPC` transporte toute la configuration administrative en HTTPS ; l'isolation sur `VMnet5 (172.16.1.0/24)` empêche l'écoute passive, l'injection de faux états et l'exposition de l'administration aux segments utilisateurs/DMZ/HONEYPOT.
  - *Disponibilité* : évite qu'une saturation LAN ne retarde la synchronisation d'états lors d'un failover.
- **51. Différence entre CARP, pfsync et XMLRPC ?**
  - **CARP** : redondance de passerelle L2/L3 (VIP + MAC virtuelle `00:00:5e:00:01:<VHID>`, élection `MASTER`/`BACKUP`).
  - **pfsync** : réplication temps réel de la table d'états noyau (`pf`) pour maintenir les sessions établies.
  - **XMLRPC** : réplication de la configuration applicative (`config.xml` : règles, NAT, alias, VIP, certificats) en HTTPS.
- **52. Pourquoi modifier les adresses IP et le hostname après clonage ?**
  - Éviter les conflits d'adresses IP/ARP dès le démarrage simultané des deux nœuds (vérifier aussi la régénération des MAC), et distinguer clairement chaque nœud dans la WebGUI, SSH et les journaux.
- **53. Limites observées lors du basculement ?**
  - Micro-coupure transitoire (~1–3 s sur panne brutale), absence de VIP CARP côté WAN en labo DHCP (les sessions NAT sortantes doivent être réouvertes sur la nouvelle IP WAN), et données locales non répliquées (alertes Suricata locales, baux DHCP sans failover).
- **54. Suricata est-il actif sur les deux nœuds après basculement ?**
  - Oui (cloné après installation et téléchargement ETOpen), vérifié sur `pfSense2` : processus `/usr/local/bin/suricata -i em3 -D`, mode `PROMISC`, 11 549 signatures chargées, et alertes `9000001`/`9000002` journalisées dans `alerts.log` pendant le rôle `MASTER`.
- **55. Contrôles supplémentaires avant production ?**
  - VIP CARP côté WAN (`/29` public + Outbound NAT sur VIP), durcissement (mots de passe, certificats TLS reconnus, clés SSH, retrait accès admin WAN), synchronisation dédiée *Suricata > Sync* + tuning avant IPS, *DHCP Failover*, centralisation SIEM (`SOC`) et anti-affinité matérielle.
