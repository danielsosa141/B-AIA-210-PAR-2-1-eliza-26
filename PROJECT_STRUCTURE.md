# Chatbot Salle de Sport - Structure du Projet

## Apercu
Ce projet implemente un chatbot IA pour une salle de sport, construit from scratch sans utiliser une solution de chatbot prete a l'emploi.

## Structure des Fichiers

```
├── main.py                 # Point d'entree - demarre le bot sur la plateforme choisie
├── chatbot_core.py         # Logique principale (intentions, entites, generation de reponse)
├── api_integration.py      # Client API pour les services de la salle de sport
├── message_handlers.py     # Gestionnaires specifiques a Discord, Telegram, Slack, Teams
├── database.py             # Modeles SQLAlchemy et initialisation base de donnees
├── config.py               # Gestion de la configuration
├── utils.py                # Fonctions utilitaires (texte, validation, formatage)
├── requirements.txt        # Dependances Python
├── .env.example            # Modele des variables d'environnement
├── .gitignore              # Regles Git ignore
├── tests/
│   ├── test_chatbot.py     # Tests unitaires du noyau chatbot
│   └── test_api.py         # Tests unitaires de l'integration API
└── README.md               # Documentation du projet
```

## Description des Fichiers

### Fichiers Principaux

- main.py: Initialise le chatbot et le lance sur la plateforme choisie.

- chatbot_core.py: Ceur du chatbot. Contient la classe GymChatbot avec:
  - Pretraitement des messages
  - Classification d'intention
  - Extraction d'entites
  - Generation de reponse
  - Gestion du contexte utilisateur

- api_integration.py: Gere les appels API lies a la salle de sport:
  - Recherche de cours
  - Consultation des coachs
  - Reservation de seances
  - Suivi d'abonnement
  - Gestion de codes promo
  - Horaires d'ouverture

- message_handlers.py: Gestionnaire abstrait + implementations par plateforme.

### Fichiers de Support

- database.py: Modeles ORM pour:
  - User: Profil utilisateur
  - Membership: Informations d'abonnement
  - ClassSession: Cours et seances
  - UserPreference: Preferences utilisateur
  - ConversationHistory: Historique des messages
  - PromoCode: Promotions disponibles

- config.py: Parametres application:
  - Environnements dev/prod/test
  - Jetons plateformes
  - Configuration base de donnees
  - Endpoints API

- utils.py: Fonctions utilitaires:
  - Nettoyage de texte
  - Extraction email/telephone/localisation
  - Formatage de dates et horaires
  - Resume de reservation
  - Similarite textuelle

## Flux de Travail

1. L'utilisateur envoie un message
2. Le gestionnaire plateforme transmet au noyau chatbot
3. Le chatbot:
   - pretraite le texte
   - detecte l'intention
   - extrait les entites
   - consulte le contexte et l'API si besoin
4. Reponse generee puis renvoyee a l'utilisateur

## Composants a Completer

### 1. Intentions
- Salutation / Aide
- Recherche de cours
- Horaires de cours
- Reservation de seance
- Etat abonnement
- Gestion compte
- Code promotionnel
- Reclamation / Feedback

### 2. Generation de Reponses
- Reponses basees regles
- Reponses contextuelles
- Reponses basees sur donnees API
- Gestion des erreurs et cas limites

### 3. NLP
- Extraction d'entites (date, heure, type de cours, coach)
- Score de confiance d'intention
- Gestion de l'etat conversationnel

### 4. Integration Plateformes
- Choix de la plateforme principale (ex: Discord)
- Gestion des tokens et credentials
- Handlers specifiques par plateforme

### 5. Integration Donnees
- API reelle ou donnees mockees
- Cache des cours/coachs
- Historique des reservations
- Personnalisation selon l'historique utilisateur

## Installation

### Prerequis
- Python 3.8+
- pip

### Etapes

1. Cloner le repo
```bash
git clone <repository_url>
cd <project_directory>
```

2. Creer un environnement virtuel
```bash
python -m venv venv
source venv/bin/activate
```

3. Installer les dependances
```bash
pip install -r requirements.txt
```

4. Configurer l'environnement
```bash
cp .env.example .env
```

5. Initialiser la base
```bash
python -c "from database import init_db; init_db()"
```

6. Lancer le bot
```bash
python main.py
```

## Configuration

Configurer .env avec:
- Discord token
- Telegram token
- API key de la salle de sport
- URL base API
- URL de base de donnees

## Tests

```bash
python -m pytest tests/
```

ou

```bash
python -m unittest discover tests
```

## Prochaines Etapes

1. Finaliser la classification d'intention
2. Implementer la generation de reponse
3. Integrer API salle de sport
4. Ajouter persistance et personnalisation
5. Completer les tests d'integration

## Notes Architecture

- Design modulaire et testable
- Facile a etendre a d'autres plateformes
- Gestion du contexte utilisateur
- Approche data-driven

## Dependances Principales

- python-dotenv
- discord.py
- python-telegram-bot
- Flask
- SQLAlchemy
- NLTK / spaCy
- requests
