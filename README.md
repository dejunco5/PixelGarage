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
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # fill in MONGO_URL, SECRET_KEY, PADDLE_ENV at minimum
.venv/bin/uvicorn server:app --reload --port 8000
```

Requires a MongoDB instance — point `MONGO_URL` at a real MongoDB (local or Atlas).

Image uploads (scans, avatars, event covers, share cards) require object
storage — set `STORAGE_ENDPOINT_URL`/`STORAGE_BUCKET`/`STORAGE_ACCESS_KEY_ID`/
`STORAGE_SECRET_ACCESS_KEY` to a Cloudflare R2 bucket (or any S3-compatible
provider). Use a separate bucket for local dev than production.

### Frontend

```
cd frontend
yarn install
cp .env.example .env   # REACT_APP_BACKEND_URL should match the backend port
yarn start
```

Runs at http://localhost:3000, proxying API calls to `REACT_APP_BACKEND_URL`.
