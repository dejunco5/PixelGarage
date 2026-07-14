# PixelGarage — PRD

## Original Problem Statement
Build an app that recognizes car make & model from an image, then renders a clean, high-definition, cell-shaded pixel art sprite of the car in the image.

## User Choices
- Input: upload from device + live camera capture
- Recognition model: Gemini 3.1 Pro (`gemini-3.1-pro-preview`)
- Sprite generation: Gemini Nano Banana (`gemini-3.1-flash-image-preview`)
- History gallery: yes
- Style: modern clean HD cell-shaded

## Architecture
- Backend: FastAPI (`/app/backend/server.py`), MongoDB (`car_records`), emergentintegrations (LlmChat) with EMERGENT_LLM_KEY.
- Frontend: React + Tailwind + sonner + lucide-react + react-webcam. Retro-futuristic neon terminal aesthetic (Unbounded + JetBrains Mono).
- Images stored as base64 data URLs in MongoDB.

## API
- POST /api/recognize {image_base64} -> car record (make/model/year/color/body_type/confidence/description/original_image/sprite_image)
- GET /api/history -> list (desc by created_at)
- GET /api/history/{id}, DELETE /api/history/{id}

## Implemented (2026-07-14)
- Car recognition via Gemini vision (structured JSON parse)
- Cell-shaded HD pixel sprite generation via Nano Banana using source photo as reference
- Upload + live camera capture with HUD viewfinder
- Processing overlay with fake diagnostic logs + scan laser
- Result view: source vs sprite, stats grid, download sprite
- Bento history gallery with hover original->sprite swap + delete
- Verified end-to-end (testing agent: 100% backend, 100% frontend)

## Backlog
- P1: Payload size guard on /api/recognize; graceful Unknown fallback when JSON parse fails
- P2: History pagination; share/export sprite; multiple sprite style presets (16-bit/retro)
- P2: Restrict CORS origins; migrate to FastAPI lifespan handler

## Next Tasks
- Await user feedback on sprite style; consider style presets and shareable sprite links.
