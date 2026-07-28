# PixelGarage

React + FastAPI + MongoDB vehicle-recognition and pixel-art garage/community app.

## Stack

- `frontend/` — Create React App (via craco) + shadcn/Radix UI + Tailwind
- `backend/` — FastAPI + Motor (async MongoDB driver)

## Local setup

### Backend

```
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env   # fill in MONGO_URL, SECRET_KEY, PADDLE_ENV at minimum
.venv/bin/uvicorn server:app --reload --port 8000
```

`requirements-dev.txt` substitutes for two packages in `requirements.txt` that
are only reachable from Emergent's private CDN/package index and won't
install outside the Emergent platform:

- `emergentintegrations` → a local editable stub at `backend/dev_stubs/emergentintegrations`
  (just enough for `services/ai.py`'s import to succeed). Set `AI_PROVIDER=google`
  in `.env` to use the real (Gemini-key) AI path in development.
- the custom `litellm` wheel → the public PyPI release of the same version.

If you don't have a MongoDB instance handy, set `MONGO_URL=mongomock://localhost`
in `.env` to run against an in-memory mock (see `backend/core/db.py`) — no
persistence across restarts, and some advanced aggregation/text-search queries
aren't supported. Point `MONGO_URL` at a real MongoDB (local or Atlas) for
full functionality.

### Frontend

```
cd frontend
yarn install
cp .env.example .env   # REACT_APP_BACKEND_URL should match the backend port
yarn start
```

Runs at http://localhost:3000, proxying API calls to `REACT_APP_BACKEND_URL`.
