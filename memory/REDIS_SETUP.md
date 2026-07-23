# Provision Redis for PixelGarage (Upstash)

The app is already Redis-ready. No code changes are needed — you only add a
`REDIS_URL` environment variable in your deploy settings. When set, caching +
coordination are shared across all backend pods. If it's ever unreachable, the
app safely falls back to a per-process cache, so nothing breaks.

## Step 1 — Create a Redis database on Upstash
1. Go to https://console.upstash.com and sign up / log in (free tier is fine).
2. Click **Create Database**.
3. Name it e.g. `pixelgarage-prod`.
4. **Type:** choose **Regional** (cheaper/lower latency than Global for a single deploy region).
5. **Region:** pick the region closest to your production deployment.
6. Leave **TLS/SSL enabled** (default). Click **Create**.

## Step 2 — Copy the TLS connection string
1. Open the database you just created.
2. In the **Details** section, find the connection string.
3. Use the **`rediss://`** URL (TLS). It looks like:
   ```
   rediss://default:<PASSWORD>@<HOST>.upstash.io:6379
   ```
   > Tip: On Upstash, the "Redis" tab or "Connect" → "redis-cli"/"Node/Python"
   > view shows the full `rediss://...` string. Copy that whole value.

⚠️ Treat this URL as a secret — do not paste it into chat or commit it to git.

## Step 3 — Add REDIS_URL to your deploy settings
1. Open your Emergent deployment settings → **Environment Variables**.
2. Add a new variable:
   - **Key:** `REDIS_URL`
   - **Value:** the full `rediss://...` string from Step 2
3. Save.

## Step 4 — Redeploy production
Trigger a production redeploy so the new env var is picked up.

## Step 5 — Validation (tell me once it's deployed)
After redeploy, I'll confirm:
- Backend health is 200.
- No Redis connection errors in backend logs.
- Cache reads/writes actually hit Redis (not the local fallback).
- If running multiple pods, the cache is shared across them.

## Notes
- The client is built with `redis.asyncio.from_url(REDIS_URL)` in
  `backend/core/cache.py`, which natively supports the `rediss://` TLS scheme.
- `redis==8.0.1` is already installed in the backend.
- Free-tier Upstash has a command/day limit; the app uses short-TTL caching on
  a handful of hot endpoints, so this is comfortably within free limits for
  typical traffic. Upgrade the Upstash plan if you scale up.
- For infra/scaling limits beyond this, contact support@emergent.sh.
