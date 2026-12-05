# MultiBot

Bot Discord tout-en-un pour la gestion d'une faction **Paladium** : alertes de base, économie en coins, boutique de grades, recrutement automatisé, statistiques des membres et intégration de l'API officielle Paladium.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![discord.py](https://img.shields.io/badge/discord.py-2.x-5865F2?logo=discord&logoColor=white)

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Commandes](#commandes)
- [Installation](#installation)
- [Configuration](#configuration)
- [Structure du projet](#structure-du-projet)

---

## Fonctionnalités

### 🛡️ Check BC (surveillance de la base)
- Panel avec boutons **RAS** / **Alerte 1 à 4** (assaut wither, sable cassé, tunnel, ennemis aux alentours)
- Mention `@everyone` à chaque alerte, conservation des 2 derniers checks seulement
- Rappel automatique `@here` si aucun check n'a été fait depuis un délai configurable (45 min par défaut)

### 🏁 Événements Paladium
- Notification automatique **10 minutes avant chaque « À Vos Marques »**, avec le détail de la quête et un fil de discussion
- Comptage automatique des participations (captures d'écran postées dans le fil)
- Annonce de la **nouvelle quête de faction** chaque samedi à 19h

### 💰 Économie et boutique
- Système de **coins** attribués par le staff, avec classement
- **Boutique de grades** (Brise → Notus → Meltem → Velora → Zéphyr) respectant la hiérarchie
- Ticket d'achat privé puis validation ou refus par le staff, avec logs

### 📝 Recrutement
- Panel d'ouverture de ticket de candidature
- **Entretien automatique** de 10 questions dans le ticket
- Envoi de la candidature complète au staff, avec boutons **Accepter** / **Refuser**

### 📊 Statistiques des membres
- Suivi par membre : boss tués, checks BC effectués, « À Vos Marques » réalisés

### 🔍 API Paladium
- Profil d'un joueur (argent, temps de jeu, niveaux de métiers…)
- Profil d'une faction (niveau, XP, membres, emblème)
- Quête de faction en cours et prochain « À Vos Marques »

### 🔨 Modération et logs
- Ban avec message privé au membre sanctionné
- Expulsion automatique de quiconque écrit dans un salon piège
- Logs : départs, messages supprimés, connexions vocales, modifications de rôles
- Gestion des absences avec rôle dédié

---

## Commandes

### Membres de la faction
| Commande | Description |
|---|---|
| `/coins` | Affiche ton solde de coins |
| `/baltop` | Classement des coins de la faction |
| `/absence <raison> <date>` | Déclare une absence jusqu'à une date (`JJ/MM/AAAA`) |

### Tout le monde
| Commande | Description |
|---|---|
| `/player_profil <pseudo>` | Profil Paladium d'un joueur |
| `/faction_profil <nom>` | Profil Paladium d'une faction |
| `/qdf` | Quête de faction en cours |
| `/avosmarques` | Prochain « À Vos Marques » |
| `/boss_info <boss>` | Statistiques d'un boss |

### Staff
| Commande | Description |
|---|---|
| `/g_coin <membre> <montant>` | Donne des coins |
| `/r_coin <membre> <montant>` | Retire des coins |
| `/user <membre>` | Solde de coins d'un membre |

### Administrateurs
| Commande | Description |
|---|---|
| `/send_bc_panel` | Envoie le panel Check BC |
| `/stop_alerte` · `/resume_alerte` | Coupe ou relance les rappels de check BC |
| `/set_time_alert <minutes>` | Modifie le délai des rappels de check BC |
| `/send_shop` | Envoie la boutique de grades |
| `/send_remote_button` | Envoie le panel de recrutement |
| `/send_avosmarques` | Envoie le panel « À Vos Marques » |
| `/start_notifications` · `/stop_notifications` | Active ou coupe les notifications d'événements |
| `/test_notification` | Déclenche manuellement une notification |
| `/member <membre> [reset]` | Statistiques d'un membre (`reset: oui` pour les remettre à zéro) |
| `/boss_winner <membre>` | Ajoute un boss tué à un membre |
| `/reset <id>` | Réinitialise les statistiques d'un membre |
| `/ban <membre> <raison>` | Bannit un membre |
| `/delete_all_channels` | Supprime tous les salons de la catégorie actuelle |
| `!sync` | Synchronise les commandes slash avec Discord |

---

## Installation

### Prérequis
- Python **3.10** ou plus récent
- Un bot créé sur le [Discord Developer Portal](https://discord.com/developers/applications), avec les **3 Privileged Gateway Intents** activés
- Une clé API [Paladium](https://api.paladium.games)

### Étapes

```bash
git clone https://github.com/Addd78/MultiBot.git
cd MultiBot
pip install -r requirements.txt
```

Crée ensuite le fichier `.env` (voir [Configuration](#configuration)), puis lance le bot :

```bash
python main.py
```

Au premier lancement, tape `!sync` dans un salon pour enregistrer les commandes slash.

---

## Configuration

### Secrets

Copie `.env.example` en `.env` et remplis les valeurs :

```env
DISCORD_TOKEN=ton_token_discord
PALADIUM_API_KEY=ta_cle_api_paladium
```

> ⚠️ Le fichier `.env` est ignoré par Git. Ne le partage jamais.

### Identifiants Discord

Les IDs des salons et des rôles sont définis en haut des fichiers concernés : `core/config.py` pour les rôles principaux et le salon de logs, et chaque fichier de `modules/` pour ses propres salons. Remplace-les par ceux de ton serveur.

### Fichiers de données

Le bot enregistre ses données dans des fichiers `.json` à la racine. Ils sont ignorés par Git, sauf `emojis.json`. Certains doivent exister avant le premier lancement :

| Fichier | Contenu initial | Utilisé par |
|---|---|---|
| `absence.json` | `{}` | `/absence` |
| `infos_boss.json` | données des boss | `/boss_info` |

Les autres fichiers sont créés automatiquement.

---

## Structure du projet

```
MultiBot/
├── main.py                 # Point d'entrée
├── requirements.txt
├── .env.example
├── emojis.json             # Emojis personnalisés utilisés par le bot
├── core/
│   ├── bot.py              # Instance du bot, !sync, démarrage
│   ├── config.py           # Secrets et IDs principaux
│   └── utils.py            # Fonctions communes (JSON, embeds, emojis)
├── modules/
│   ├── absences.py         # Gestion des absences
│   ├── avosmarques.py      # Événements « À Vos Marques » et quête de faction
│   ├── check_bc.py         # Panel et rappels Check BC
│   ├── coins.py            # Économie
│   ├── shop.py             # Boutique de grades
│   ├── stats.py            # Statistiques des membres
│   ├── paladium.py         # Commandes de l'API Paladium
│   ├── recrutement.py      # Tickets et entretien de recrutement
│   └── moderation.py       # Ban et nettoyage de salons
└── events/
    ├── logs.py             # Logs du serveur
    ├── messages.py         # Salon piège et réponses au recrutement
    └── errors.py           # Gestion des erreurs des commandes
```

---

## Auteur

Développé par **[Addd78](https://github.com/Addd78)**.
