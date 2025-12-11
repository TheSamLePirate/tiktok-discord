# TikTok Discord Bot

Un bot Discord pour surveiller les lives TikTok surveillés et gérer un calendrier d'événements live. Ce bot notifie un canal Discord spécifique lorsqu'un utilisateur suivi passe en live sur TikTok.

## Fonctionnalités

*   **Surveillance Live TikTok** : Vérifie périodiquement si les utilisateurs configurés sont en live et envoie une notification dans un salon Discord.
*   **Gestion de Calendrier** : Permet de planifier et de lister des événements de live futurs.
*   **Commandes Slash** : Interface facile à utiliser directement dans Discord pour ajouter/supprimer des utilisateurs et gérer le calendrier.
*   **Génération d'Images** : Génère des images de calendrier pour une vue d'ensemble du mois ou de la journée.

## Prérequis

*   Python 3.8+
*   Un token de bot Discord
*   Les bibliothèques Python listées dans `requirements.txt`

## Installation

1.  Clonez ce dépôt :
    ```bash
    git clone <votre-repo-url>
    cd tiktok-discord
    ```


2.  Créez un environnement virtuel :
    ```bash
    python -m venv .venv
    ```

3.  Activez l'environnement virtuel :
    *   Sur macOS et Linux :
        ```bash
        source .venv/bin/activate
        ```
    *   Sur Windows :
        ```bash
        .venv\Scripts\activate
        ```

4.  Installez les dépendances :
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

Le bot utilise un fichier `.env` pour le token Discord et un fichier `config.json` pour le reste de la configuration.

### 1. Fichier .env

Créez un fichier nommé `.env` à la racine du projet et ajoutez-y votre token Discord :

```env
DISCORD_TOKEN=VOTRE_TOKEN_DISCORD_ICI
```

### 2. Fichier config.json

Si ce fichier n'existe pas, créez-le à la racine du projet avec le contenu suivant :

```json
{
    "channel_id": 123456789012345678,
    "tiktok_users": ["utilisateur1", "utilisateur2"],
    "check_interval": 60
}
```

*   **channel_id** : L'ID (entier) du salon Discord où les notifications de live seront envoyées. (mode developpeur dans discord , clic-droit sur le salon -> copy id)
*   **tiktok_users** : Une liste de noms d'utilisateurs TikTok à surveiller au démarrage. le @username sans le @
*   **check_interval** : L'intervalle en secondes entre chaque vérification (par défaut 60 secondes).

## Utilisation

Pour lancer le bot :

```bash
python bot.py
```

Le bot se connectera à Discord et TikTok et commencera à surveiller les utilisateurs listés.

## Commandes Disponibles

Le bot utilise les commandes "Slash" (/).

### Gestion des Utilisateurs

*   `/ajouter_utilisateur [username]` : Ajoute un utilisateur TikTok à la liste de surveillance.
*   `/supprimer_utilisateur [username]` : Retire un utilisateur TikTok de la liste.
*   `/lister_utilisateurs` : Affiche la liste des utilisateurs actuellement surveillés.

### Gestion du Calendrier

*   `/ajouter_live [username] [title] [from_date] [to_date]` : Ajoute un événement au calendrier.
    *   Format de date : `YYYY-MM-DD HH:MM`
*   `/supprimer_live [event_id]` : Supprime un événement par son ID.
*   `/lister_lives [month] [year] [username]` : Liste les événements (filtres optionnels).
*   `/afficher_calendrier_lives [month] [year]` : Génère et envoie une image du calendrier pour le mois donné.
*   `/afficher_calendrier_jour [days]` : Affiche le planning pour un jour spécifique (0 = aujourd'hui, 1 = demain, etc.).

## Structure du Projet

*   `bot.py` : Le fichier principal contenant la logique du bot et les commandes.
*   `calendar_manager.py` : Gestion des données du calendrier (ajout, suppression, récupération).
*   `calendar_renderer.py` : Génération des images de calendrier.
*   `config.json` : Fichier de configuration.
*   `requirements.txt` : Liste des dépendances Python.
