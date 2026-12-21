# UniFlow • v0.1.0

Gestion des étudiants, formations et inscriptions. Site local pédagogique sans authentification, à utiliser avec des données fictives. Nécessite Python 3.11 ou 3.12. Toutes les commandes se lancent à la racine du dépôt uniflow sous PowerShell.

## Démarrer sur Windows

Si tu as téléchargé UniFlow.zip, tu peux installer les sources et démarrer l'application depuis le dossier du dépôt avec la commande suivante. Docker Desktop doit être démarré pour cette option.

```powershell
python "$HOME\Downloads\UniFlow.zip" --postgres
```

Le lanceur sauvegarde les fichiers remplacés à côté du dépôt. Il fusionne les exclusions de Git. Il utilise le Python de .venv et y installe les dépendances. Si .env est absent, --postgres crée une configuration PostgreSQL locale avec un mot de passe aléatoire. Si .env existe, vérifie ses valeurs avant de le réutiliser. Aucune commande Git n'est exécutée.

Sans --postgres et sans DATABASE_URL, le démarrage utilise uniflow.db (SQLite local). Les données ne sont pas transférées entre SQLite et PostgreSQL. Avec --copier, le lanceur installe uniquement les sources. Relancer le ZIP est inutile une fois les sources installées.

## Installation manuelle ou depuis Git

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Pour PostgreSQL, si .env n'existe pas, copier .env.example vers .env puis définir le même mot de passe hexadécimal aléatoire dans les deux lignes. Vérifier que .env et .venv/ sont ignorés par Git. Ne jamais publier le mot de passe. La base locale utilise le port 55432.

## Redémarrer avec PostgreSQL

```powershell
docker compose up -d --wait db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

L'API initialise les tables manquantes au démarrage. Le volume Docker conserve les données après un arrêt. Ne pas changer le mot de passe d'un volume déjà initialisé sans modifier aussi le rôle PostgreSQL.

- Application sur http://127.0.0.1:8000
- Swagger sur http://127.0.0.1:8000/docs
- État et base utilisée sur http://127.0.0.1:8000/health/ready
- État du processus sur /health et /health/live

## Parcours

Créer un étudiant puis une formation. Dans Inscriptions, choisir les deux fiches. Une seule inscription active est autorisée par couple. Seules les inscriptions actives occupent une place. Les fiches liées à des inscriptions sont protégées contre la suppression. Sélectionner une catégorie sur le tableau pour rechercher, modifier ou supprimer ses fiches.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Les tests utilisent par défaut une base temporaire SQLite. Pour vérifier PostgreSQL, définir UNIFLOW_TEST_URL avec l'URL SQLAlchemy d'une base PostgreSQL dédiée, vide et jetable. Les tests écrivent dans cette base. Ne jamais utiliser les identifiants de la base de travail.

## Structure

- app/main.py regroupe les routes FastAPI.
- app/database.py configure SQLAlchemy.
- app/models.py définit les tables et les contraintes.
- app/schemas.py valide les entrées et décrit les réponses.
- app/services.py applique les règles métier.
- app/static/ contient les pages, styles et interactions.
- tests/test_api.py vérifie les opérations principales.

Première version locale. Le déploiement Kubernetes, le pipeline, la supervision et les migrations Alembic font partie des prochaines phases.
