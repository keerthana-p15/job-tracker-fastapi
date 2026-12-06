# Job Application Tracker API (FastAPI)

REST API to track job applications. JWT auth, per-user data isolation, SQL database (SQLite or MySQL),
pytest tests, Docker, and GitHub Actions CI.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs for interactive Swagger UI.

## Endpoints
| Method | Path | Description |
|---|---|---|
| POST | /auth/register | Create account |
| POST | /auth/login | Get JWT (form fields: username, password) |
| POST | /applications | Add application |
| GET | /applications?status_filter=&q= | List / filter / search |
| GET | /applications/stats | Count per status |
| GET/PUT/DELETE | /applications/{id} | Read / update / delete |

## Tests
```bash
pytest -v
```

## Docker
```bash
docker build -t job-tracker-fastapi .
docker run -p 8000:8000 -e SECRET_KEY=change-me job-tracker-fastapi
```

## Config (env vars)
- `SECRET_KEY` – JWT signing key (required in production)
- `DATABASE_URL` – default `sqlite:///./tracker.db`; MySQL: `mysql+pymysql://user:pass@host/db`
