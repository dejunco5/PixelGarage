# Art Garage

Art Garage (https://artgarage.app) is a web app for car spotters. Members photograph
vehicles, AI identifies them, and each spot becomes a collectible artwork in one of
many art styles (including the Technical family: Blueprint, Technical Cutaway,
Exploded View, X-Ray View, Patent Drawing). Members build a garage, earn badges and
quests, share to the community feed, record driving routes and join meetups.

Web only — there is no mobile app in this repo.

## Stack

- `frontend/` — Create React App (via craco) + shadcn/Radix UI + Tailwind
- `backend/` — FastAPI + Motor (async MongoDB driver)

Outside services (all owner accounts): MongoDB Atlas (production), Cloudflare R2
(image storage), Upstash Redis (cache/rate limits), Resend (email), OpenAI
(moderation), Google Gemini (members bring their own key), browser Web Push (VAPID).

For a map of the code, see `memory/CODE_ATLAS.md`.

## Local setup

### Backend

```
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # at minimum MONGO_URL, DB_NAME, SECRET_KEY, APP_URL
.venv/bin/uvicorn server:app --reload --port 8001
```

- Needs a MongoDB instance (local or Atlas) via `MONGO_URL`.
- Image uploads need S3-compatible storage: `STORAGE_ENDPOINT_URL`, `STORAGE_BUCKET`,
  `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY` (use a separate bucket or
  prefix from production).
- Optional: `REDIS_URL`, `RESEND_API_KEY`, `OPENAI_API_KEY`, VAPID keys. See
  `backend/core/config.py` for the full list and production requirements.

### Frontend

```
cd frontend
yarn install
cp .env.example .env   # REACT_APP_BACKEND_URL=http://localhost:8001
yarn start
```

Runs at http://localhost:3000. All API routes are under `/api`.

## Development

Development happens in Emergent (preview environment); changes reach GitHub via
Emergent's "Save to GitHub", and production is deployed from Emergent.
