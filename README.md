# test-session-fastapi

API backend pour l'application Angular `test-frontend` (gestion de sessions d'éligibilité et de leurs sites).  
Réalisée avec FastAPI, SQLModel et SQLite.

## Lancement

Nécessite Python 3.12+ et [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run test-session-fastapi
```

Le serveur démarre sur `http://localhost:8000` (Swagger dispo sur `http://localhost:8000/docs`).  
La base SQLite (`eligibility.db`) et ses tables sont créées automatiquement au premier lancement.

## Configuration

Les paramètres peuvent être surchargés via un fichier `.env` ou des variables d'environnement :

```env
DATABASE_URL=sqlite:///./eligibility.db
MAX_SITES_PER_SESSION=10
CORS_ORIGINS=["http://localhost:4200"]
```

## Endpoints

- `GET /sessions` — liste les sessions
- `POST /sessions` — crée une session (génère un code `[A-Z0-9]{5}`)
- `GET /sessions/{code}` — détail d'une session
- `DELETE /sessions/{code}` — supprime une session et ses sites
- `GET /sessions/{code}/sites` — liste les sites d'une session
- `POST /sessions/{code}/sites` — ajoute un site (bloqué au-delà de `MAX_SITES_PER_SESSION`)
- `DELETE /sessions/{code}/sites/{id}` — supprime un site

## Tests

```bash
uv run pytest
```
