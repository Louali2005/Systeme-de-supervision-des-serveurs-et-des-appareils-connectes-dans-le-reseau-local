# Système de supervision des serveurs et des appareils connectés dans le réseau local

Ce projet est une application web écrite avec Flask. Elle interroge les machines du réseau local avec le protocole SNMP et affiche leur état dans le navigateur.

## Fonctionnalités

- Ajout et suppression d’appareils à partir de leur adresse IP
- Suivi du CPU et de la RAM (une mesure environ toutes les 5 secondes) avec graphique
- Informations système : nom, OS, uptime, ports TCP et UDP
- Contrôle quotidien de chaque appareil (vérifié, bon ou mauvais)
- Gestion des utilisateurs (ajout, modification, suppression)
- Journalisation des actions dans `logs/loggingss.log`

## Technologies

Python, Flask, Flask-SQLAlchemy, SQLite, SNMP v2c (Net-SNMP), HTML/CSS, Chart.js

## Prérequis

- Python 3.10 ou plus récent
- Git
- Les commandes `snmpget` et `snmpwalk` (Net-SNMP), qui ne s’installent pas avec `pip`
- Un agent SNMP activé sur chaque appareil à superviser
- Un accès Internet dans le navigateur (Chart.js est chargé depuis un CDN)

## Installation

### 1. Installer Net-SNMP sur la machine de supervision

Ubuntu / Debian :

```bash
sudo apt update
sudo apt install snmp
```

Windows : installez Net-SNMP, ajoutez son dossier `bin` au `PATH`, puis rouvrez le terminal.

Vérification :

```bash
snmpget -V
```

### 2. Cloner le projet

```bash
git clone https://github.com/VOTRE-UTILISATEUR/Systeme-de-supervision-des-serveurs-et-des-appareils-connectes-dans-le-reseau-local.git
cd Systeme-de-supervision-des-serveurs-et-des-appareils-connectes-dans-le-reseau-local
```

### 3. Créer et activer l’environnement virtuel

Linux / macOS :

```bash
python3 -m venv env
source env/bin/activate
```

Windows (PowerShell) :

```powershell
python -m venv env
env\Scripts\Activate.ps1
```

### 4. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 5. Créer le dossier des journaux

L’application ne démarre pas sans ce dossier.

```bash
mkdir logs
```

S’il existe déjà, ignorez le message d’erreur.

## Configurer les appareils à superviser

Exemple pour un serveur Ubuntu / Debian :

```bash
sudo apt install snmpd
sudo nano /etc/snmp/snmpd.conf
```

Dans ce fichier, adaptez les lignes suivantes (remplacez le réseau par le vôtre) :

```text
agentaddress udp:161
rocommunity public 192.168.1.0/24
```

Supprimez ou commentez les autres lignes `agentaddress` et `rocommunity` qui limitent l’accès, puis redémarrez le service :

```bash
sudo systemctl restart snmpd
```

Le pare-feu doit autoriser le port **UDP 161** depuis la machine de supervision.

Testez depuis la machine de supervision (remplacez l’adresse IP) :

```bash
snmpget -v 2c -c public 192.168.1.10 .1.3.6.1.2.1.1.5.0
```

La commande doit afficher le nom de l’appareil.

## Lancement

Depuis le dossier du projet :

```bash
python app.py
```

Ouvrez ensuite <http://localhost:5000>.

| Identifiant | Mot de passe |
|-------------|--------------|
| `admin`     | `admin`      |

**Changez ce mot de passe dès la première connexion** (menu `users`, puis `Update`).

## Utilisation

1. Connectez-vous.
2. Saisissez l’adresse IP d’un appareil et cliquez sur `add server`.
3. **Redémarrez l’application** (`Ctrl+C`, puis `python app.py`) pour lancer la collecte sur le nouvel appareil.
4. Cliquez sur `monitor` pour voir les informations et le graphique.
5. Utilisez les colonnes `Check` et `Status` pour le contrôle quotidien.

Pour les rôles, saisissez `admin` pour un administrateur. Tout autre rôle donne un accès sans droits d’administration.

## Structure du projet

```text
├── app.py            # Routes Flask et point d'entrée
├── calculs.py        # Calcul CPU/RAM et threads de supervision
├── receiver.py       # Commandes SNMP
├── models.py         # Modèles de la base de données
├── templates/        # Pages HTML
├── static/css/       # Feuille de style
├── logs/             # Journaux
└── requirements.txt
```

La base SQLite est créée automatiquement dans `instance/supervision.db`.

## Problèmes fréquents

| Problème | Solution |
|----------|----------|
| `FileNotFoundError` sur `logs/loggingss.log` | Créez le dossier `logs` et lancez la commande depuis la racine du projet. |
| CPU et RAM à 0 % | Vérifiez `snmpd`, la communauté, le pare-feu et le test `snmpget`. |
| Aucune donnée pour un nouvel appareil | Redémarrez l’application. |
| `TypeError: cannot unpack non-iterable NoneType object` au démarrage | Aucun appareil n’est encore enregistré. Ajoutez-en un, puis redémarrez. |

## Limites connues et sécurité

Ce projet est destiné à l’apprentissage et à un réseau local de confiance. **Ne l’exposez pas sur Internet.**

- L’adresse IP saisie n’est pas validée et passe dans une commande shell : un administrateur peut exécuter des commandes sur la machine.
- La clé secrète Flask est écrite dans le code.
- Le mode `debug=True` est activé et l’application écoute sur tout le réseau (`0.0.0.0`).
- Les mots de passe sont hachés en SHA-256 sans sel.
- Les formulaires n’ont pas de protection CSRF.
- La communauté SNMP `public` est utilisée et SNMP v2c n’est pas chiffré.
- La suppression d’un appareil échoue s’il a déjà un contrôle quotidien.
