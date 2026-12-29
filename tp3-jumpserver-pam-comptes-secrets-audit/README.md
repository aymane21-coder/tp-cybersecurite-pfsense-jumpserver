# 🔑 TP 3 — Gestion des comptes, protection des secrets et audit avec JumpServer (PAM)

> **Master 2 Cybersécurité** — Suite du TP JumpServer : découverte automatisée (`DISCOVERY-DMZ-01`), envoi contrôlé du compte `pamtest` (`ENVOI-TEST-DMZ`), chiffrement & sauvegarde à séparation des responsabilités (`BACKUP-ADMIN-DMZ-01`), référencement applicatif (`ROUNDCUBE-DMZ`), et audit complet des sessions & activités sur **`DMZ-WEB-01 (192.168.20.5)`**.

[← Retour au sommaire global](../README.md)

---

## 1. État initial & Vérification de l'actif (`C01`, `C02`)

| `C01_Actif_DMZ` — Actif `DMZ-WEB-01 (192.168.20.5)` | `C02_Comptes_DMZ` — Comptes Linux et privilèges |
| :---: | :---: |
| ![C01 Actif DMZ](./images/C01_Actif_DMZ.png) | ![C02 Comptes DMZ](./images/C02_Comptes_DMZ.png) |

---

## 2. PARTIE A — Découverte des comptes Linux (`C03`, `C04`, `C05`)

1. **Paramètre Ansible** : `Paramètres > Fonctionnalités > Centre de tâches` → **`Isolation Docker pour Ansible` désactivée** (`ANSIBLE_DOCKER_ENABLED=false`).
2. **Tâche `DISCOVERY-DMZ-01`** : exécutée sur `DMZ-WEB-01` avec le compte privilégié **`adminsys`** → **Succès (`6.31 s`)**, **5 comptes Linux** découverts et synchronisés (`adminsys`, `operateur`, `technicien`, `root`, `client`).

![C03 Paramètres Ansible](./images/C03_Parametres_Ansible.png)

| `C04_Discovery_Formulaire` — Tâche `DISCOVERY-DMZ-01` | `C05_Discovery_Resultat` — Historique d'exécution (`Succès`) |
| :---: | :---: |
| ![C04 Discovery](./images/C04_Discovery_Formulaire.png) | ![C05 Discovery Result](./images/C05_Discovery_Resultat.png) |

---

## 3. PARTIE B — Envoi du compte de test `pamtest` (`C06`, `C07`)

- Tâche **`ENVOI-TEST-DMZ`** exécutée via `adminsys` (`sudo → root`) avec *Vérifier la connexion après modification* activé → **Succès (`6.36 s`)**.
- Vérification directe sur `DMZ-WEB-01` :
```bash
client@DMZ-WEB-01:~$ id pamtest
uid=1004(pamtest) gid=1005(pamtest) groupes=1005(pamtest)
```

| `C06_Envoi_Formulaire` — Tâche `ENVOI-TEST-DMZ` | `C07_Pamtest_Verification` — Historique (`Succès`) |
| :---: | :---: |
| ![C06 Envoi](./images/C06_Envoi_Formulaire.png) | ![C07 Pamtest](./images/C07_Pamtest_Verification.png) |

---

## 4. PARTIE C — Chiffrement & Sauvegarde sécurisée des secrets (`C08`, `C09`, `C10`)

- **Préférences de chiffrement (`C08`)** : clé de chiffrement de fichier configurée pour **`admin`** et **`admin.m2`** *(mot de passe jamais conservé dans le compte rendu)*.
- **Tâche `BACKUP-ADMIN-DMZ-01` (`C09`, `C10`)** : type `Hôte / Linux`, méthode `E-mail` avec **Mot de passe divisé (Split password)** et **2 destinataires distincts** (`Administrator / admin` et `Administrateur / admin.m2`).
- **Résultat réel observé** : génération et division de la clé sur **7 comptes sauvegardés** (`0.07 s`) ; livraison e-mail en attente de configuration d'un relais SMTP externe (*constat documenté honnêtement conformément aux exigences du TP*).

![C08 Chiffrement](./images/C08_Chiffrement.png)

| `C09_Backup_Destinataires` — Tâche `BACKUP-ADMIN-DMZ-01` | `C10_Backup_Historique` — Historique d'exécution |
| :---: | :---: |
| ![C09 Backup](./images/C09_Backup_Destinataires.png) | ![C10 Backup Hist](./images/C10_Backup_Historique.png) |

---

## 5. PARTIE D — Référencement d'une application Web (`C11`)

- Entrée **`ROUNDCUBE-DMZ`** créée dans `PAM > Intégration des applications` avec l'IP `192.168.20.5` et le compte applicatif dédié `roundcube-app` (**distinct de `adminsys`**).
- Vérification de `http://192.168.20.5` : Nginx répond en `HTTP 200` (page par défaut Nginx ; Roundcube PHP non installé dans la VM, limite fonctionnelle documentée : la création de l'entrée ne garantit pas à elle seule le SSO).

![C11 Roundcube](./images/C11_Roundcube.png)

---

## 6. PARTIE E — Audit des sessions et des activités (`C12`, `C12b`)

Session SSH réelle établie via **JumpServer Koko (port 2222)** par **`Administrateur (admin.m2)`** vers **`DMZ-WEB-01 (192.168.20.5)`** avec le compte coffre-fort **`adminsys`**, entièrement tracée et rejouable dans **Sessions historiques**.

| `C12_Audit` — `PAM > Sessions du compte` (Sessions historiques) | `C12b_Activites` — `PAM > Activités du compte` |
| :---: | :---: |
| ![C12 Audit](./images/C12_Audit.png) | ![C12b Activites](./images/C12b_Activites.png) |

---

## 7. Bilan des 12 preuves (Section 18)

| N° | Preuve attendue | Fichier | Statut & Résultat observé |
| :-: | :--- | :--- | :--- |
| **1** | Actif `DMZ-WEB-01` & comptes | `C01`, `C02` | ✅ `192.168.20.5` dans `/DEFAULT/DMZ`, inventaire cohérent. |
| **2** | Paramètre Ansible | `C03` | ✅ `Isolation Docker pour Ansible` désactivée. |
| **3** | Tâche `DISCOVERY-DMZ-01` | `C04` | ✅ Configurée avec `adminsys` privilégié. |
| **4** | Journal de découverte | `C05` | ✅ **Succès** (`6.31 s`), 5 comptes Linux découverts et synchronisés. |
| **5** | Tâche `ENVOI-TEST-DMZ` | `C06` | ✅ Compte `pamtest` + vérification post-modification. |
| **6** | Vérification `pamtest` | `C07` + CLI | ✅ **Succès** (`6.36 s`) et `uid=1004(pamtest) gid=1005(pamtest)`. |
| **7** | Préférences de chiffrement | `C08` | ✅ Configuré pour `admin` et `admin.m2`, sans mot de passe visible. |
| **8** | Tâche `BACKUP-ADMIN-DMZ-01` | `C09` | ✅ *Mot de passe divisé*, 2 destinataires distincts (`admin`, `admin.m2`). |
| **9** | Historique & fichier backup | `C10` | ✅ 7 comptes sauvegardés (`0.07 s`), relais SMTP documenté en attente. |
| **10** | Application `ROUNDCUBE-DMZ` | `C11` | ✅ Créée avec `192.168.20.5` et compte applicatif dédié (`roundcube-app`). |
| **11** | Accès Roundcube | `C11` + HTTP | ✅ `http://192.168.20.5` HTTP 200 (Nginx actif ; Roundcube non installé documenté). |
| **12** | Sessions & activités | `C12`, `C12b` | ✅ Session SSH `admin.m2 → adminsys@DMZ-WEB-01` enregistrée et rejouable. |

---

## 8. Réponses aux questions de synthèse (Section 19)

- **52. Pourquoi `adminsys` est-il choisi comme compte d'exécution de la découverte ?**
  - Les playbooks Ansible de découverte et d'envoi requièrent des droits système élevés (`sudo → root`) pour interroger l'inventaire complet et créer/modifier des utilisateurs ; seul `adminsys` appartient à `sysadmins`.
- **53. Différence entre compte privilégié Linux et compte applicatif Roundcube ?**
  - `adminsys` administre l'OS (`root`/SSH), tandis que le compte applicatif Roundcube est limité à la couche messagerie Web (principe du moindre privilège : empêche une escalade Web → `root`).
- **54. Pourquoi vérifier le résultat d'une tâche après lancement ?**
  - Un statut « lancé » ou « terminé » peut masquer un filtre vide (`0 comptes`), une erreur SSH/sudo ou un relais SMTP absent ; la vérification du journal et de la cible (`id pamtest`) confirme l'effet réel.
- **55. Quel risque la sauvegarde à deux destinataires réduit-elle ?**
  - Le risque d'abus interne (*insider threat*) et de compromission unique (*dual control / split knowledge* : aucun individu seul ne peut déchiffrer l'ensemble des secrets).
- **56. Pourquoi ne pas conserver le mot de passe de chiffrement dans le compte rendu ?**
  - Un compte rendu partagé ou archivé en clair exposerait immédiatement toutes les sauvegardes chiffrées ; il doit rester dans un gestionnaire de mots de passe sécurisé.
- **57. La création de `ROUNDCUBE-DMZ` prouve-t-elle que le SSO fonctionne ?**
  - **Non.** L'entrée déclare seulement une intégration dans JumpServer ; le SSO (SAML/OIDC) et l'injection d'identifiants doivent être configurés et testés séparément.
- **58. Quelles informations d'une session permettent un audit ?**
  - L'utilisateur JumpServer (`admin.m2`), l'IP source, l'actif cible (`DMZ-WEB-01`), le compte utilisé (`adminsys`), le protocole (`ssh`), les horodatages/durée, l'enregistrement rejouable et l'historique des commandes.
