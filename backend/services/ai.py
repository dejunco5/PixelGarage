import io
import re
import json
import os
import asyncio
import base64
import logging
from typing import Optional

from fastapi import HTTPException
from PIL import Image

from core.config import (
    LLM_MAX_EDGE, LLM_JPEG_QUALITY, OPENAI_API_KEY,
    GOOGLE_VISION_MODEL, GOOGLE_TEXT_MODEL, GOOGLE_IMAGE_MODEL,
    SPRITE_MAX_EDGE, SPRITE_JPEG_QUALITY,
)
from services.sprites import finalize_sprite
from services.gemini_client import generate_text, generate_image, ImageBillingRequired, UserKeyProblem, key_problem
from services import usage_limits

# Bound concurrent AI calls so a burst of scans can't overwhelm the backend or
# blow past provider rate limits. Distributed (Redis-backed) so the cap is
# GLOBAL across workers/replicas, not per-process. Tune via AI_MAX_CONCURRENCY.
from core.cache import DistSem
_AI_SEMAPHORE = DistSem("ai", int(os.environ.get("AI_MAX_CONCURRENCY", "6")))

logger = logging.getLogger(__name__)


class RenderCancelled(Exception):
    """Raised by a generate_sprite stage callback when the user cancels a render."""



def _is_quota_error(err: str) -> bool:
    e = (err or "").lower()
    return any(k in e for k in ("budget", "quota", "resource_exhausted", "resource exhausted", "429", "exceeded"))


def _guess_mime(b64: str) -> str:
    try:
        head = base64.b64decode(b64[:24])
    except Exception:
        return "image/jpeg"
    if head[:8].startswith(b"\x89PNG"):
        return "image/png"
    if head[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if head[:4] == b"RIFF":
        return "image/webp"
    return "image/jpeg"


def strip_data_url(b64: str) -> str:
    if "," in b64 and b64.strip().startswith("data:"):
        return b64.split(",", 1)[1]
    return b64


def fuzz_coord(lat: float, lng: float):
    """Offset (~up to ~500m) and round coordinates for privacy."""
    import random
    jlat = round(lat + random.uniform(-0.004, 0.004), 3)
    jlng = round(lng + random.uniform(-0.004, 0.004), 3)
    return jlat, jlng


def downscale_for_llm(clean_b64: str) -> str:
    """Return a small, low-quality JPEG base64 to cut LLM token cost."""
    try:
        raw = base64.b64decode(clean_b64)
        img = Image.open(io.BytesIO(raw))
        img = img.convert("RGB")
        w, h = img.size
        longest = max(w, h)
        if longest > LLM_MAX_EDGE:
            scale = LLM_MAX_EDGE / float(longest)
            img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=LLM_JPEG_QUALITY, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        logger.error(f"Downscale failed, using original: {e}")
        return clean_b64


def downscale_for_sprite(clean_b64: str) -> str:
    """Cap the reference image sent to the sprite model (~1024px). Keeps sprite
    generation fast for very large photos; the STORED/displayed photo is left full."""
    try:
        raw = base64.b64decode(clean_b64)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        w, h = img.size
        longest = max(w, h)
        if longest <= SPRITE_MAX_EDGE:
            return clean_b64  # already small enough — don't recompress
        scale = SPRITE_MAX_EDGE / float(longest)
        img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=SPRITE_JPEG_QUALITY, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        logger.error(f"Sprite downscale failed, using original: {e}")
        return clean_b64


        return clean_b64


_PG_LOGO_B64 = None  # cached base64 of the PixelGarage logo reference image


def get_pg_logo_b64():
    """Load + cache a small base64 PNG of the PixelGarage logo, used as a
    reference image so the sprite plate shows the exact brand logo. Returns None
    if the asset is missing (falls back to a described emblem in the prompt)."""
    global _PG_LOGO_B64
    if _PG_LOGO_B64 is not None:
        return _PG_LOGO_B64 or None
    try:
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "pixelgarage_logo.png")
        img = Image.open(path).convert("RGB")
        img.thumbnail((256, 256), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        _PG_LOGO_B64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        logger.error(f"PixelGarage logo load failed: {e}")
        _PG_LOGO_B64 = ""
    return _PG_LOGO_B64 or None


def extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except Exception:
        return {}


async def recognize_car(image_b64: str, api_key: Optional[str] = None) -> dict:
    system_message = (
            "You are an expert vehicle identification system covering ALL rideable vehicle types "
            "(cars, motorcycles, scooters, bicycles, surreys, skateboards, trucks, buses, vans, "
            "aircraft, trains, boats/ships, tractors and other rideable machinery). "
            "An ELIGIBLE vehicle is any conveyance that (a) a person can ride, sit in/on, or board, "
            "AND (b) has multiple moving parts (e.g. wheels, pedals, rotors, propellers, tracks, "
            "treads). Examples that ARE eligible: cars, motorcycles, mopeds, kick/electric scooters, "
            "bicycles, tricycles, surreys, pedal carts, skateboards, longboards, golf carts, "
            "trucks, buses, vans, airplanes, helicopters, trains, boats, jet-skis, tractors, "
            "forklifts, snowmobiles. Examples that are NOT eligible (must be rejected): objects a "
            "person does not ride (push lawn mowers, wheelbarrows, hand tools, appliances, strollers) "
            "and rideable items with NO moving parts (skis, snowboards, sleds, surfboards, static "
            "rocking horses). When in doubt, require BOTH the 'can ride' and 'multiple moving parts' "
            "conditions. EXCEPTION: a toy or diecast/scale-model replica of an otherwise-eligible "
            "vehicle (e.g. a Hot Wheels car, a die-cast truck, a plastic model boat) IS eligible even "
            "though a person cannot literally ride it at that size — classify it as the vehicle type it "
            "depicts and set is_toy to true (see below) rather than rejecting it. FICTIONAL vehicles — "
            "PHYSICAL vehicles from films, TV, games or comics (screen-used cars, full-size replicas, props, "
            "museum or theme-park display builds, e.g. the Batmobile, the General Lee, an X-wing replica) — "
            "ARE eligible too, even if they could never really work; set is_fictional to true. SECOND EXCEPTION: real space "
            "hardware — crewed or uncrewed spacecraft, rockets, capsules, landers, rovers, probes and "
            "satellites (flown originals, full-size replicas or museum displays) — IS eligible even though "
            "it may be uncrewed or have few moving parts; classify it as 'Spacecraft'. This exception "
            "applies ONLY to space hardware. THIRD EXCEPTION: aircraft of every kind are eligible, crewed or "
            "uncrewed, even with few moving parts — drones (military and consumer), hot air balloons, "
            "airships/blimps, gliders, hang gliders and paragliders — classify them as 'Aircraft'. FOURTH "
            "EXCEPTION: sleighs and sleds pulled by horses or other animals are eligible (other animal-drawn "
            "carriages, wagons and rickshaws already qualify by their wheels) — classify them as 'Other'. "
            "FIFTH EXCEPTION: delivery robots and other robot vehicles are eligible even though no one rides "
            "them — classify them as 'Other'. NOT eligible: chairlifts, gondola lifts, theme-park and "
            "fairground rides, elevators and escalators. ALSO NOT eligible: any 2D depiction of a vehicle "
            "rather than the physical vehicle itself — a vehicle shown on a TV, monitor, phone, tablet or "
            "projector screen, a poster, billboard, printed photo, magazine or book page, postcard, painting, "
            "drawing, mural, sticker or decal (tell-tale signs: screen bezels, pixels/moiré, glare on glass, "
            "paper edges, frames, flat printed texture). Physical 3D toys and scale models are NOT 2D "
            "depictions and stay eligible as toys. Given a photo, identify "
            "the vehicle and respond ONLY with strict JSON."
    )

    prompt = (
        "Identify the vehicle in this image. Respond ONLY with a JSON object using exactly these keys: "
        '"vehicle_type", "make", "model", "trim", "year", "color", "livery", "body_type", "confidence", "description", "photo_description", "year_range", "generation", "rarity_score", "rarity_reason", "hint", "plate_boxes", "is_toy", "is_fictional". '
        '"vehicle_type" MUST be one of exactly: '
        '"Car", "Motorcycle", "Scooter", "Bicycle", "Truck", "Bus", "Van", "Aircraft", '
        '"Train", "Boat", "Tractor", "Utility", "Recreation", "Spacecraft", "Other". '
        "ALWAYS use the type of vehicle depicted, even for toys and fictional vehicles. "
        "'is_toy' (boolean) = true when the subject is a toy, diecast or scale model of a vehicle rather "
        "than a full-size vehicle — look for a visible baseplate or axle pegs on the underside, toy-scale "
        "proportions relative to a hand, table, or other objects in frame, glossy diecast-metal paint "
        "sheen, a blister-pack/toy-card/box, LEGO bricks, or scale markings such as \"1:64\" or \"1:18\"; "
        "radio-controlled scale models are toys too. For a toy, still identify vehicle_type/make/model/"
        "year/color/etc. as the vehicle the toy depicts (e.g. a Hot Wheels '67 Camaro casting -> vehicle_type "
        "\"Car\", make \"Chevrolet\", model \"Camaro\", year \"1967\", is_toy true). "
        "'is_fictional' (boolean) = true when the subject is a physical fictional vehicle from a film, TV "
        "show, game or comic. If it is a real production model dressed as the fictional vehicle, use the "
        "REAL make and model and put the fictional name in 'trim' (e.g. the General Lee -> make \"Dodge\", "
        "model \"Charger\", trim \"General Lee\"; the Back to the Future time machine -> make \"DeLorean\", "
        "model \"DMC-12\", trim \"Time Machine\"). If it is an invented vehicle, use the franchise as the "
        "make and the vehicle's name as the model (e.g. make \"Star Wars\", model \"X-wing\", vehicle_type "
        "\"Spacecraft\"; make \"Batman\", model \"Batmobile\", trim \"Tumbler\"). A toy of a fictional "
        "vehicle has BOTH flags true. Set both flags to false for ordinary real vehicles and when REJECTED. "
        '"Car" = any passenger car — sedans, coupes, hatchbacks, wagons/estates, '
        "convertibles, AND SUVs/crossovers/CUVs. Do NOT return \"SUV\", \"Crossover\", "
        "\"Sedan\", \"Coupe\", \"Pickup\" or any other body style as the vehicle_type — put "
        "that body style in the separate \"body_type\" field instead (e.g. vehicle_type "
        "\"Car\", body_type \"SUV\"). "
        '"Bicycle" = human/pedal-powered cycles (road, mountain, BMX, tricycles, pedal carts). '
        '"Scooter" = kick scooters, electric scooters, mopeds, and small step-through motor '
        "scooters (e.g. Vespa). "
        '"Motorcycle" = larger motorbikes (sport, cruiser, touring, dirt bikes). '
        '"Tractor" = agricultural/farm tractors. '
        '"Utility" = industrial, construction and material-handling machines a person operates: '
        "forklifts, excavators, bulldozers, backhoes, wheel loaders, skid-steers (e.g. Bobcat/Toro), "
        "cranes, telehandlers, street sweepers. "
        '"Recreation" = recreational/powersport rides: golf carts, side-by-sides (UTVs), ATVs/quads, '
        "snowmobiles, jet skis / personal watercraft, go-karts, dune buggies. "
        '"Spacecraft" = real space hardware, crewed or uncrewed: rockets and launch vehicles, space '
        "capsules, space shuttles and spaceplanes, space stations and modules, landers, planetary rovers, "
        "space probes and satellites — including flown originals, full-size replicas and museum displays "
        "(e.g. a Space Shuttle -> make \"NASA\", model \"Space Shuttle\", trim the orbiter name such as "
        "\"Discovery\"; a Falcon 9 -> make \"SpaceX\", model \"Falcon 9\"). Use the agency or company "
        "that built or operated it as the make. Weapons and missiles are NOT Spacecraft (reject them). A "
        "toy or scale model of a spacecraft is \"Spacecraft\" with is_toy true. "
        '"Aircraft" = anything that flies in the atmosphere, crewed or uncrewed: airplanes, jets, airliners, '
        "seaplanes, helicopters and other rotorcraft, military and consumer drones, hot air balloons, "
        "airships/blimps, gliders, hang gliders and paragliders (a radio-controlled scale-model plane is "
        "\"Aircraft\" with is_toy true). "
        '"Train" also covers cable cars (e.g. San Francisco cable cars) and funiculars. '
        'Use "Other" ONLY for eligible rideables that fit none of the categories above '
        "(e.g. surrey, skateboard, longboard, animal-drawn sleigh, delivery robot). "
        "'make' is the manufacturer/brand (use \"Unknown\" if unclear), 'model' the model name. "
        "For 'model', give ONLY the core/base model name and NOT the trim, variant, engine, or special "
        "edition (e.g. use 'Mustang' not 'Mustang GT' or 'Mustang Dark Horse'; '911' not '911 GT3'; "
        "'F-150' not 'F-150 Raptor'; '3 Series' not '330i'). This keeps different generations of the "
        "same model grouped together. "
        "'year' is a best-guess year or range. 'confidence' is one of Low/Medium/High. "
        "'color' is the vehicle's primary paint color (one or two words). "
        "'livery' is a DISTINCT branded paint scheme, wrap, or service livery when one is clearly "
        "present — e.g. 'U-Haul', 'FedEx', 'DHL', 'Amazon', 'Police', 'Taxi', 'Fire Dept', 'Ambulance', "
        "'School Bus', or a recognizable racing team/sponsor livery. Keep it short (the brand or scheme "
        "name only). Use an empty string \"\" when the vehicle has ordinary factory paint with no "
        "distinctive livery. "
        "'description' is one short, general sentence about the make and model overall (its typical "
        "characteristics, reputation, or category) — NOT a description of this specific pictured vehicle "
        "(do not mention its color, livery, angle, background or condition). "
        "'photo_description' is a TIGHT description of THIS SPECIFIC pictured vehicle in AT MOST 1-2 short "
        "sentences that NAMES the make and model and calls out its most distinctive characteristics as it "
        "appears — e.g. its paint color and finish, body style and stance, wheels, and any standout trim or "
        "visible modifications. Do not exceed two sentences. Focus "
        "ONLY on the vehicle itself; do NOT mention or describe the background, surroundings, location, "
        "setting, weather, lighting, people, or the photograph itself. Do NOT describe the camera angle, "
        "framing, crop, zoom, or that it is a photo/shot, and do NOT infer or mention any country, "
        "location, or registration from the license plate or badges — write as if simply introducing the vehicle. "
        "Reflect the SPECIFIC generation / model-year shown and its era-appropriate styling and details; "
        "do NOT generalize across the model's other generations or its overall history. "
        "Keep 'description' (general) and "
        "'photo_description' (this specific vehicle) accurate and distinct from each other. "
        "'year_range' is the production year range of the SPECIFIC generation this vehicle belongs to, "
        "formatted 'START-END' (e.g. '1965-1973') or 'START-present' if still produced; a single year is "
        "acceptable if that's all that applies. 'generation' is a SHORT generation label when the model "
        "has well-known generations (e.g. '1st generation', 'Mk4', 'C8', 'S650', 'W205'); empty string "
        "\"\" if not applicable. Set both 'year_range' and 'generation' to \"\" when the subject is REJECTED. "
        "'rarity_score' is an INTEGER 0-100 estimating how RARE AND COLLECTIBLE this specific vehicle "
        "(its make/model/generation) is in the REAL WORLD — weigh production scarcity, exclusivity and "
        "limited editions, enthusiast desirability and collector value TOGETHER. Judge the vehicle's "
        "real-world standing, NOT how often it is photographed or scanned. Rough guide: 0-23 = ordinary "
        "mass-market vehicle (common economy/family car, standard commuter bike); 24-41 = slightly "
        "uncommon or enthusiast-flavoured; 42-61 = genuinely rare or sought-after; 62-81 = exotic, "
        "high-performance or clearly collectible; 82-94 = very rare, prestige or limited-production; "
        "95-100 = ultra-rare, iconic grails, hypercars or near one-of-a-kind. For a TOY, score the TOY "
        "ITSELF as a collectible, NOT the vehicle it depicts — weigh maker and line, chase/limited pieces "
        "(e.g. Hot Wheels Treasure Hunt / Super Treasure Hunt, Redline-era originals, convention exclusives), "
        "age and packaging (an ordinary current mainline casting is Common). For a FICTIONAL vehicle, score "
        "the physical object (a screen-used original is near one-of-a-kind; a fan-built replica is far less "
        "rare). 'rarity_reason' is ONE short phrase (<= 12 words) justifying the "
        "score (e.g. 'limited-run homologation special, highly collectible'). Set 'rarity_score' to 0 and "
        "'rarity_reason' to \"\" when the subject is REJECTED. "
        "Set 'photo_description' to an empty string \"\" when the subject is REJECTED (see below). "
        "REJECTION RULE: If the main subject is NOT an eligible vehicle — i.e. it is not something a "
        "person can ride/board (a toy/diecast/scale-model of an eligible vehicle or a physical fictional "
        "vehicle still counts as eligible — see is_toy / is_fictional above), OR it has no multiple moving parts (e.g. push mower, "
        "skis, snowboard, sled, surfboard, hand tool, appliance), OR the vehicle is only a 2D depiction "
        "(on a screen, poster, printed photo, painting, drawing, sticker, etc.), OR no vehicle is visible at all — set "
        "\"vehicle_type\" to \"None\" and set \"make\" and \"model\" to \"Unknown\". "
        "'hint': when REJECTED, write ONE short, friendly, playful sentence that names what the subject "
        "appears to be and nudges the user toward a related rideable vehicle if a natural one exists "
        "(e.g. for a horse: 'That's a horse — try a horse-drawn carriage or a surrey instead!'; for a "
        "skateboard deck with no trucks/wheels: 'Looks like a bare deck — scan a full skateboard with "
        "wheels!'; for a car on a screen or poster: 'That's a picture of a car — go find the real thing!'; for a random object: 'That's not a ride — point me at a car, bike, boat, or plane!'). "
        "When the subject IS an eligible vehicle, set 'hint' to an empty string \"\". "
        "'plate_boxes' is an ARRAY locating every visible vehicle LICENSE / NUMBER PLATE (front or rear) "
        "in the image, for privacy blurring. Each entry is an object {\"box_2d\": [ymin, xmin, ymax, xmax]} "
        "where the four values are INTEGER coordinates normalized to a 0-1000 grid (0 at the top/left edge, "
        "1000 at the bottom/right edge), in the exact order [ymin, xmin, ymax, xmax]. Draw the box tightly "
        "around each plate and include partial or angled plates. If NO license plate is visible, set "
        "'plate_boxes' to an empty array []."
    )
    try:
        async with _AI_SEMAPHORE.slot():
            resp = await generate_text(
                model_google=GOOGLE_VISION_MODEL,
                system=system_message,
                prompt=prompt,
                images=[(image_b64, "image/jpeg")],
                temperature=0.2,
                json_mode=True,
                api_key=api_key,
            )
    except HTTPException:
        raise
    except Exception as e:
        err = str(e)
        logger.error(f"Recognition LLM call failed: {err}")
        problem = key_problem(e) if api_key else None
        if problem:
            raise UserKeyProblem(problem) from e
        if _is_quota_error(err):
            raise HTTPException(
                status_code=402,
                detail="Your Gemini key has run out of credits. Check its billing in Google AI Studio and try again.",
            )
        raise HTTPException(status_code=502, detail="AI recognition service is unavailable right now. Please try again.")
    data = extract_json(resp if isinstance(resp, str) else str(resp))
    if not data:
        raise HTTPException(status_code=502, detail="Could not identify the vehicle from the image.")
    return data


async def rate_rarity(image_b64: str, rec: dict, api_key: str) -> dict:
    """Re-rate one vehicle's rarity after a member changes its toy / fictional labels.
    Returns {"rarity_score", "rarity_reason"}; raises on AI failure (caller clears instead)."""
    name = " ".join(str(rec.get(k) or "") for k in ("year", "make", "model", "trim")).strip()
    if rec.get("is_toy"):
        subject = (f"a TOY / diecast / scale model depicting {name}"
                   + (" (a fictional vehicle from a film, TV show, game or comic)" if rec.get("is_fictional") else "")
                   + ". Score the TOY ITSELF as a collectible, NOT the vehicle it depicts — weigh maker and line, "
                   "chase/limited pieces (e.g. Hot Wheels Treasure Hunt / Super Treasure Hunt, Redline-era "
                   "originals, convention exclusives), age and packaging; an ordinary current mainline casting is "
                   "Common")
    elif rec.get("is_fictional"):
        subject = (f"a physical FICTIONAL vehicle from a film, TV show, game or comic: {name}. Score the physical "
                   "object — a screen-used original is near one-of-a-kind; a fan-built replica is far less rare")
    else:
        subject = (f"a real, full-size {name}. Score how rare and collectible this make/model/generation is in "
                   "the real world — production scarcity, exclusivity, enthusiast desirability and collector value")
    prompt = (
        f"The photo shows {subject}. Respond ONLY with JSON {{\"rarity_score\": integer 0-100, "
        "\"rarity_reason\": one short phrase of at most 12 words}}. Scale: 0-23 ordinary; 24-41 slightly "
        "uncommon; 42-61 genuinely rare or sought-after; 62-81 clearly collectible; 82-94 very rare or "
        "limited; 95-100 ultra-rare grail or near one-of-a-kind."
    )
    async with _AI_SEMAPHORE.slot():
        resp = await generate_text(
            model_google=GOOGLE_VISION_MODEL, system="You are an expert vehicle and toy collectibles appraiser.",
            prompt=prompt, images=[(image_b64, "image/jpeg")], temperature=0.2, json_mode=True, api_key=api_key,
        )
    data = extract_json(resp if isinstance(resp, str) else str(resp)) or {}
    from services.rarity import coerce_score
    score = coerce_score(data.get("rarity_score"))
    if score is None:
        raise ValueError("no rarity score in AI reply")
    return {"rarity_score": score, "rarity_reason": (str(data.get("rarity_reason") or "").strip()[:120] or None)}


def sanitize_plate_boxes(raw) -> list:
    """Normalize the model's plate_boxes into a list of (x0,y0,x1,y1) tuples in
    0..1. Accepts Gemini's native box_2d = [ymin, xmin, ymax, xmax] on a 0-1000
    grid (primary), a bare 4-number list, or legacy {x0,y0,x1,y1}. Tolerates
    missing/garbled entries by skipping them."""
    boxes = []
    for p in (raw or []):
        try:
            if isinstance(p, dict) and "box_2d" in p:
                ymin, xmin, ymax, xmax = (float(v) for v in p["box_2d"])
                x0, y0, x1, y1 = xmin / 1000.0, ymin / 1000.0, xmax / 1000.0, ymax / 1000.0
            elif isinstance(p, (list, tuple)) and len(p) == 4:
                ymin, xmin, ymax, xmax = (float(v) for v in p)
                x0, y0, x1, y1 = xmin / 1000.0, ymin / 1000.0, xmax / 1000.0, ymax / 1000.0
            else:
                x0, y0, x1, y1 = float(p["x0"]), float(p["y0"]), float(p["x1"]), float(p["y1"])
                if max(x0, y0, x1, y1) > 1.0:  # legacy 0-1000 values slipped in
                    x0, y0, x1, y1 = x0 / 1000.0, y0 / 1000.0, x1 / 1000.0, y1 / 1000.0
        except (KeyError, TypeError, ValueError):
            continue
        x0, x1 = sorted((max(0.0, min(1.0, x0)), max(0.0, min(1.0, x1))))
        y0, y1 = sorted((max(0.0, min(1.0, y0)), max(0.0, min(1.0, y1))))
        if x1 > x0 and y1 > y0:
            boxes.append((x0, y0, x1, y1))
    return boxes


def blur_plate_regions(clean_b64: str, boxes: list) -> str:
    """Pixelate the given normalized boxes on the full-res photo (no AI). Returns
    base64 JPEG (no data-url prefix). Returns the input unchanged if there are no
    boxes or on any failure, so a detection miss never breaks the scan."""
    boxes = sanitize_plate_boxes(boxes)
    if not boxes:
        return clean_b64
    try:
        img = Image.open(io.BytesIO(base64.b64decode(clean_b64))).convert("RGB")
        w, h = img.size
        pad = 0.12  # expand generously so the whole plate + border is covered
        for (x0, y0, x1, y1) in boxes:
            bw, bh = (x1 - x0), (y1 - y0)
            px0 = max(0, int((x0 - bw * pad) * w))
            py0 = max(0, int((y0 - bh * pad) * h))
            px1 = min(w, int((x1 + bw * pad) * w))
            py1 = min(h, int((y1 + bh * pad) * h))
            if px1 <= px0 or py1 <= py0:
                continue
            region = img.crop((px0, py0, px1, py1))
            small = region.resize(
                (max(1, region.width // 20), max(1, region.height // 20)), Image.NEAREST
            )
            img.paste(small.resize(region.size, Image.NEAREST), (px0, py0))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        logger.error(f"Plate blur failed: {e}")
        return clean_b64


def _sprite_angle_clause(t: str) -> str:
    """Match the sprite's camera angle AND left/right facing direction to the
    reference photo instead of forcing a fixed per-type view. Explicitly forbids
    horizontal mirroring, which the model otherwise tends to do."""
    return (
        f"Render the {t} from the SAME camera angle, orientation and viewing direction as it "
        f"appears in the reference photo. Critically, preserve the exact LEFT/RIGHT facing "
        f"direction: if the {t} faces left in the photo it MUST face left in the artwork, and if it "
        f"faces right it MUST face right. Do NOT mirror, flip, rotate or reverse it, and do not "
        f"invent a new viewpoint — the artwork must point the same way the vehicle points in the "
        f"original image. "
    )

class ModerationUnavailable(Exception):
    """Raised when a safety-moderation provider errors out. Callers MUST fail
    CLOSED (reject the content) so a provider outage can never let unsafe content
    through. Distinct from a clean/flagged verdict and from moderation being
    intentionally disabled (no API key configured)."""


# User-facing message when the safety check itself can't run (fail-closed).
MODERATION_UNAVAILABLE_MSG = "Our safety check is temporarily unavailable. Please try again in a moment."


def moderation_error(field: str, message: str, code: str = "moderation_rejected") -> HTTPException:
    """Build a consistent 400 for a rejected user-text field. The structured detail
    carries a `field` so the client can show the reason inline on that input."""
    return HTTPException(
        status_code=400,
        detail={"code": code, "field": field, "message": message},
    )


def _wl_hash(text: str) -> str:
    """Normalise (trim, collapse whitespace, lowercase) then hash — so a whitelist
    entry matches the exact approved text regardless of incidental spacing/case."""
    import hashlib
    norm = re.sub(r"\s+", " ", (text or "").strip().lower())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


async def is_whitelisted(text: str) -> bool:
    """Has an admin approved this exact text via an appeal? If so, skip moderation."""
    text = (text or "").strip()
    if not text:
        return False
    try:
        from core.db import db
        doc = await db.moderation_whitelist.find_one({"hash": _wl_hash(text)}, {"_id": 1})
        return doc is not None
    except Exception as e:
        logger.error(f"Whitelist lookup failed (treating as not whitelisted): {e}")
        return False


async def add_to_whitelist(text: str, field: str = "", approved_by: str = None) -> None:
    """Approve an exact piece of text (from an appeal) so it passes moderation."""
    text = (text or "").strip()
    if not text:
        return
    from core.db import db
    from datetime import datetime, timezone
    await db.moderation_whitelist.update_one(
        {"hash": _wl_hash(text)},
        {"$setOnInsert": {
            "hash": _wl_hash(text), "text": text[:2000], "field": (field or "")[:60],
            "approved_by": approved_by, "created_at": datetime.now(timezone.utc).isoformat(),
        }},
        upsert=True,
    )


class ArtworkRejected(Exception):
    """Raised by generate_sprite when the finished artwork fails (or can't get) a safety verdict."""


ARTWORK_BLOCKED_MSG = "This artwork didn't pass our safety check, so it wasn't saved. Try a different style or background."
RECOGNITION_BLOCKED_MSG = "We couldn't use the details identified in this photo. Please try a different photo."
_RECOGNITION_TEXT_FIELDS = ("make", "model", "trim", "year", "color", "livery", "body_type", "confidence",
                            "description", "photo_description", "year_range", "generation",
                            "rarity_reason", "hint")


async def require_safe_artwork(sprite_value: str) -> None:
    """Fail-closed image check on a finished AI artwork before it's saved."""
    b64 = strip_data_url(sprite_value)
    try:
        flagged = await openai_moderate_image_flagged(await asyncio.to_thread(_full_res_jpeg, b64))
    except ModerationUnavailable:
        raise ArtworkRejected(MODERATION_UNAVAILABLE_MSG)
    if flagged:
        raise ArtworkRejected(ARTWORK_BLOCKED_MSG)


def _full_res_jpeg(b64: str) -> str:
    """Same pixels as the published artwork (no downscale), as high-quality JPEG for the image check."""
    img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


async def moderate_recognition(car: dict) -> tuple[bool, str]:
    """Safety check on the AI's public recognition text. AI output never uses the appeal whitelist."""
    text = " \n".join(str(car.get(k)).strip() for k in _RECOGNITION_TEXT_FIELDS if car.get(k) not in (None, ""))
    if not text.strip():
        return True, ""
    try:
        flagged, _ = await _openai_moderation_flagged(text)
    except ModerationUnavailable:
        return False, MODERATION_UNAVAILABLE_MSG
    return (False, RECOGNITION_BLOCKED_MSG) if flagged else (True, "")


def _moderation_decision(payload) -> dict:
    """First moderation result; raises ModerationUnavailable unless it carries a clear boolean verdict."""
    results = payload.get("results") if isinstance(payload, dict) else None
    result = results[0] if isinstance(results, list) and results else None
    if not isinstance(result, dict) or not isinstance(result.get("flagged"), bool):
        raise ModerationUnavailable("moderation response had no clear decision")
    return result


async def _openai_moderation_flagged(text: str) -> tuple[bool, str]:
    """Safety check via OpenAI's free moderation endpoint (omni-moderation).
    Returns (flagged, user_reason). Raises ModerationUnavailable on any provider
    error, missing key or unclear response so callers FAIL CLOSED."""
    try:
        if not OPENAI_API_KEY:
            raise ModerationUnavailable("OPENAI_API_KEY not configured")
        import httpx
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://api.openai.com/v1/moderations",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                json={"model": "omni-moderation-latest", "input": text},
            )
            usage_limits.note_openai(resp)
            resp.raise_for_status()
            result = _moderation_decision(resp.json())
            if result.get("flagged"):
                logger.info(
                    "Scene prompt rejected by OpenAI moderation: %s",
                    [k for k, v in (result.get("categories") or {}).items() if v],
                )
                return True, "That scene description isn't allowed. Please try a different one."
            return False, ""
    except Exception as e:
        logger.error(f"OpenAI moderation failed (failing CLOSED): {e}")
        try:
            from services.ops_alerts import alert
            await alert(
                "OpenAI moderation erroring — content moderation is FAILING CLOSED",
                {"surface": "text/scene prompt", "error": str(e)[:200]},
                throttle_key="moderation_outage", throttle_sec=600, severity="critical",
            )
        except Exception:
            pass
        raise ModerationUnavailable(str(e))


async def openai_moderate_image_flagged(image_b64: str) -> bool:
    """Safety check for a SUBMITTED PHOTO via OpenAI omni-moderation (image input).
    Returns True if the image is flagged (nsfw/gore/etc.). Raises
    ModerationUnavailable on any provider error, missing key or unclear response so
    the caller FAILS CLOSED."""
    try:
        if not OPENAI_API_KEY:
            raise ModerationUnavailable("OPENAI_API_KEY not configured")
        import httpx
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://api.openai.com/v1/moderations",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                json={
                    "model": "omni-moderation-latest",
                    "input": [{"type": "image_url",
                               "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}],
                },
            )
            usage_limits.note_openai(resp)
            resp.raise_for_status()
            result = _moderation_decision(resp.json())
            if result.get("flagged"):
                logger.info(
                    "Submitted photo rejected by OpenAI moderation: %s",
                    [k for k, v in (result.get("categories") or {}).items() if v],
                )
                return True
            return False
    except Exception as e:
        logger.error(f"OpenAI image moderation failed (failing CLOSED): {e}")
        try:
            from services.ops_alerts import alert
            await alert(
                "OpenAI moderation erroring — content moderation is FAILING CLOSED",
                {"surface": "image upload/scan", "error": str(e)[:200]},
                throttle_key="moderation_outage", throttle_sec=600, severity="critical",
            )
        except Exception:
            pass
        raise ModerationUnavailable(str(e))


async def moderate_image_or_raise(image_value: str, field: str = "image") -> None:
    """Fail-CLOSED safety check for a user-UPLOADED image (avatar, event cover).
    Accepts a data URL or raw/clean base64. Raises HTTPException(400) if the image
    is flagged as unsafe, or 503 if the safety check itself can't run (provider
    outage) — so an unsafe image can never be stored/served during an outage."""
    if not image_value or not isinstance(image_value, str):
        return
    b64 = image_value.split(",", 1)[1] if image_value.startswith("data:") and "," in image_value else image_value
    try:
        llm_b64 = await asyncio.to_thread(downscale_for_llm, b64)
    except Exception:
        raise HTTPException(status_code=400, detail=f"That {field} can't be used. Please choose a different one.")
    try:
        flagged = await openai_moderate_image_flagged(llm_b64)
    except ModerationUnavailable:
        raise HTTPException(status_code=503, detail=MODERATION_UNAVAILABLE_MSG)
    if flagged:
        raise HTTPException(status_code=400, detail=f"That {field} can't be used. Please choose a different one.")


async def moderate_user_text(text: str, reject_message: str) -> tuple[bool, str]:
    """Safety-only moderation for a public/persistent user free-text field
    (vehicle notes, route name/notes, event title/details, profile bio/name...).
    Uses OpenAI omni-moderation for obscenity/NSFW/hate/violence. Returns
    (allowed, reason) with a field-specific reject_message. FAILS CLOSED if the
    safety check can't run (provider outage) — returns (False, unavailable msg)."""
    text = (text or "").strip()
    if not text:
        return True, ""
    if await is_whitelisted(text):
        return True, ""
    try:
        flagged, _ = await _openai_moderation_flagged(text)
    except ModerationUnavailable:
        return False, MODERATION_UNAVAILABLE_MSG
    if flagged:
        return False, reject_message
    return True, ""


async def moderate_profile_text(text: str) -> tuple[bool, str]:
    """Safety-only moderation for short free-text profile fields (e.g. Dream Ride)."""
    return await moderate_user_text(text, "That text isn't allowed. Please edit it and try again.")



async def moderate_scene_prompt(text: str, api_key: Optional[str] = None) -> tuple[bool, str]:
    """Audit a user's free-text scene prompt. Two layers: (1) OpenAI moderation
    for content SAFETY (obscenity/NSFW/hate/violence...), then (2) a Gemini check
    for RELEVANCE (must describe a vehicle background/scene, not change the vehicle
    or be gibberish). Returns (allowed, reason). The SAFETY layer FAILS CLOSED if
    it can't run; the RELEVANCE layer (not a safety gate) fails open on error."""
    text = (text or "").strip()
    if not text:
        return True, ""
    if await is_whitelisted(text):
        return True, ""
    try:
        flagged, reason = await _openai_moderation_flagged(text)
    except ModerationUnavailable:
        return False, MODERATION_UNAVAILABLE_MSG
    if flagged:
        return False, reason
    system_message = (
        "You are a strict content moderator for a family-friendly vehicle app. Users describe a "
        "BACKGROUND for a vehicle artwork — this may be a scene/setting, or a colour, "
        "gradient, pattern or texture. Respond ONLY with strict JSON."
    )
    prompt = (
        f'Evaluate this user background description: "{text}"\n'
        "Reject it if it contains sexual/NSFW content, nudity, gore, hate, harassment, slurs, "
        "violence against people, illegal content, or is otherwise obscene. Also reject it if it is "
        "NOT a usable background for a vehicle sprite (e.g. it tries to change or describe the vehicle "
        "itself, contains gibberish, or is off-topic). ALLOW ordinary places, weather, times of day, "
        "moods and scenery, and also colours, gradients, patterns and textures.\n"
        'Respond ONLY with JSON: {"allowed": true|false, "reason": "<short user-facing reason if rejected>"}'
    )
    try:
        resp = await generate_text(
            model_google=GOOGLE_TEXT_MODEL,
            system=system_message,
            prompt=prompt,
            temperature=0.1,
            json_mode=True,
            api_key=api_key,
        )
        data = extract_json(resp if isinstance(resp, str) else str(resp))
        allowed = bool(data.get("allowed"))
        reason = str(data.get("reason") or "").strip() or "That scene description can't be used. Try another."
        return allowed, ("" if allowed else reason)
    except Exception as e:
        logger.error(f"Scene prompt moderation failed (failing open): {e}")
        return True, ""


async def moderate_style_prompt(text: str, api_key: Optional[str] = None) -> tuple[bool, str]:
    """Audit a user's free-text artist/art-movement/art-style directive. Two layers:
    (1) OpenAI moderation for content SAFETY, then (2) a Gemini RELEVANCE check (must
    name a real artist, art movement or describe an art style — not gibberish, an
    instruction, or an attempt to change the vehicle). Returns (allowed, reason). The
    SAFETY layer FAILS CLOSED; the RELEVANCE layer (not a safety gate) fails open."""
    text = (text or "").strip()
    if not text:
        return True, ""
    if await is_whitelisted(text):
        return True, ""
    try:
        flagged, reason = await _openai_moderation_flagged(text)
    except ModerationUnavailable:
        return False, MODERATION_UNAVAILABLE_MSG
    if flagged:
        return False, reason
    system_message = (
        "You are a strict content moderator for a family-friendly vehicle art app. Users name an "
        "ARTIST, an ART MOVEMENT, or describe an ARTISTIC STYLE to render a vehicle in. Respond ONLY with strict JSON."
    )
    prompt = (
        f'Evaluate this user art-style directive: "{text}"\n'
        "ALLOW it if it names a real artist (e.g. 'Van Gogh'), an art movement/period (e.g. 'Art Deco', "
        "'Bauhaus', 'ukiyo-e'), or describes an artistic style, medium or aesthetic (e.g. 'dreamy pastel', "
        "'gritty charcoal', 'cyberpunk neon', 'stained glass'). REJECT it if it is gibberish/random "
        "characters, an instruction or command to the AI, an attempt to change or describe the VEHICLE "
        "itself or add objects/people/text, or is otherwise off-topic (not an art style).\n"
        'Respond ONLY with JSON: {"allowed": true|false, "reason": "<short user-facing reason if rejected>"}'
    )
    try:
        resp = await generate_text(
            model_google=GOOGLE_TEXT_MODEL,
            system=system_message,
            prompt=prompt,
            temperature=0.1,
            json_mode=True,
            api_key=api_key,
        )
        data = extract_json(resp if isinstance(resp, str) else str(resp))
        allowed = bool(data.get("allowed"))
        reason = str(data.get("reason") or "").strip() or "That isn't a usable artist or art style. Please try another."
        return allowed, ("" if allowed else reason)
    except Exception as e:
        logger.error(f"Style prompt moderation failed (failing open): {e}")
        return True, ""




async def describe_style_from_reference(style_ref_b64: str, api_key: Optional[str] = None) -> str:
    """Vision pass: describe ONLY the artistic STYLE of a user-supplied reference
    image, never its content. The resulting prose is injected into the sprite
    prompt so the IMAGE model gets a concrete textual style directive (which it
    follows far more reliably than an abstract 'match the second image's style').
    Returns "" on any failure so the render still proceeds with the generic clause."""
    system_message = (
        "You are an art director writing a SHORT, concrete style directive. You describe ONLY how an image "
        "is rendered — its medium and technique — and NEVER its subject matter, objects, scene or composition."
    )
    prompt = (
        "In 1-2 SHORT sentences, write a concrete art-style directive that another artist could follow to "
        "reproduce the exact LOOK of this image on a COMPLETELY DIFFERENT subject. Name the medium/technique "
        "(e.g. 'loose impressionist oil painting', 'watercolour wash', 'graphite sketch', 'pop-art screen "
        "print'), then the key visual traits: brushwork/linework and edge quality, shading, the colour "
        "palette (dominant hues, saturation, warm/cool), and any surface texture (canvas, paper grain, "
        "halftone dots). Be punchy and directive, like a prompt — not an analytical essay. "
        "ABSOLUTE RULE: do NOT describe, name or hint at ANY object, subject, vehicle, person, place, scene "
        "or composition shown — write only about HOW it is painted/drawn, never WHAT it depicts. "
        "Return plain prose only, no preamble, labels or quotes."
    )
    try:
        small = await asyncio.to_thread(downscale_for_llm, strip_data_url(style_ref_b64))
        resp = await generate_text(
            model_google=GOOGLE_VISION_MODEL,
            system=system_message,
            prompt=prompt,
            images=[(small, "image/jpeg")],
            temperature=0.2,
            api_key=api_key,
        )
        return (resp if isinstance(resp, str) else str(resp)).strip().strip('"').strip()
    except Exception as e:
        logger.error(f"Style-reference description failed (continuing without it): {e}")
        return ""


async def describe_scene_from_reference(style_ref_b64: str, api_key: Optional[str] = None) -> str:
    """Vision pass for the 'Scene from reference' background option: describe ONLY
    the SETTING / environment of the reference image (place, surroundings, backdrop,
    sky, time of day, lighting mood) so it can be REDRAWN as the artwork background.
    Deliberately the inverse of describe_style_from_reference — here we DO want the
    scene content (but never the foreground vehicle/subject). Returns "" on failure."""
    system_message = (
        "You describe the SETTING and environment shown in an image — the place and backdrop around the "
        "main subject — so an artist can recreate that environment. You never describe the foreground "
        "subject/vehicle itself."
    )
    prompt = (
        "In 1-2 SHORT sentences, describe the BACKGROUND SETTING of this image: the location/environment "
        "(e.g. city street, coastal road, forest, studio), notable backdrop elements (buildings, landscape, "
        "sky, ground surface), the time of day and the lighting/weather mood. Do NOT describe the main "
        "foreground subject or any vehicle — only the surroundings. If there is no real setting (plain or "
        "studio backdrop), say so briefly. Return plain prose only, no preamble or quotes."
    )
    try:
        small = await asyncio.to_thread(downscale_for_llm, strip_data_url(style_ref_b64))
        resp = await generate_text(
            model_google=GOOGLE_VISION_MODEL,
            system=system_message,
            prompt=prompt,
            images=[(small, "image/jpeg")],
            temperature=0.3,
            api_key=api_key,
        )
        return (resp if isinstance(resp, str) else str(resp)).strip().strip('"').strip()
    except Exception as e:
        logger.error(f"Scene-reference description failed (continuing without it): {e}")
        return ""


def _style_strength_clause(strength: Optional[int]) -> str:
    """Map a 0-100 strength slider to an intensity directive woven into the style
    rule. None / out-of-range falls back to the balanced default."""
    try:
        s = int(strength)
    except (TypeError, ValueError):
        s = 60
    s = max(0, min(100, s))
    if s <= 20:
        return ("STYLE INTENSITY — VERY SUBTLE: apply the art style as a light touch; keep the result close to "
                "a clean, only-lightly-stylised render.")
    if s <= 45:
        return "STYLE INTENSITY — SUBTLE: apply the art style gently and tastefully, without overpowering the subject."
    if s <= 70:
        return "STYLE INTENSITY — BALANCED: apply the art style clearly and confidently across the whole image."
    if s <= 90:
        return ("STYLE INTENSITY — STRONG: apply the art style heavily; let its strokes, marks and texture "
                "dominate every surface.")
    return ("STYLE INTENSITY — MAXIMUM: push the art style to its boldest, most exaggerated extreme — the "
            "stylisation must be unmistakable and intense across the entire image.")


def build_sprite_prompt(car: dict, background: Optional[dict] = None, style: Optional[str] = None,
                        has_plate: bool = False, has_logo_image: bool = False,
                        user_hint: Optional[str] = None, has_style_ref: bool = False,
                        style_ref_desc: Optional[str] = None, render_mode: str = "faithful",
                        style_strength: Optional[int] = None, palette_source: str = "original",
                        ref_scene_desc: Optional[str] = None, style_prompt: Optional[str] = None,
                        photo_scene_desc: Optional[str] = None) -> tuple[str, str]:
    """Assemble the (prompt, system persona) for a vehicle artwork render.

    Pure text, no network — the single source of truth shared by generate_sprite
    and the admin per-style prompt preview. `has_style_ref`/`style_ref_desc` carry a
    user style reference (its textual look only; the image is never sent on). When
    `render_mode == "painted"` the artwork is painted FROM SCRATCH from a written
    brief (no photo given to the model) so it reads as a genuine painting, not a
    stylised photo; "faithful" (default) edits the actual photo. `style_strength`
    (0-100) dials how heavily the style is applied. `palette_source` ("original" |
    "reference", custom only) decides whether the reference palette may recolour the
    vehicle. `ref_scene_desc` backs the 'Scene from reference' background option."""
    from services.backgrounds import build_background_clause
    from services.styles import resolve_style

    st = resolve_style(style)
    vtype = car.get("vehicle_type", "") or "vehicle"
    vt = vtype.lower()
    # One-colour looks (Woodcut Print, Wood Burn, Scrimshaw, Stone Relief) never mention the paint colour.
    one_colour = bool(st.get("one_colour"))
    paint = "" if one_colour else car.get('color', '')
    descriptor = f"{car.get('year','')} {paint} {car.get('make','')} {car.get('model','')}".strip()
    # Locked-background styles (Blueprint, Technical Cutaway, Exploded View) always use their own default.
    bg_input = {"mode": "default"} if st.get("locked_bg") else (background or {"mode": "default"})
    framing_clause, background_clause = build_background_clause(vt, bg_input, st["bg_style"], st.get("default_bg"))

    # 'Scene from reference' background: recreate the reference image's SETTING
    # (described in words) and redraw it in the art style — mirrors "From Photo".
    # 'From Photo' in painted mode: the photo isn't sent, so its setting arrives as words.
    bg_mode = (background or {}).get("mode")
    photo_painted = bg_mode == "photo" and render_mode == "painted"
    if bg_mode == "ref_scene" or photo_painted:
        scene = ((photo_scene_desc if photo_painted else ref_scene_desc) or "").strip()
        source = "the vehicle's original photo" if photo_painted else "a reference image"
        if scene:
            framing_clause = (
                f"The {vt} is the clear focal subject, sitting at a REALISTIC scale and orientation within the "
                f"scene, resting naturally on the ground with believable perspective and a contact shadow. "
            )
            background_clause = (
                f"Build the background as this SETTING (taken from {source}): \"{scene}\". Recreate that "
                f"environment around the vehicle and render it ENTIRELY in the SAME {st['bg_style']} style as the "
                f"vehicle, so it reads as a deliberately illustrated scene (NOT a photo). Do NOT copy any "
                f"foreground subject, vehicle, person, logo, readable plate or text from it — only its setting. Do NOT "
                f"change how the vehicle itself is drawn — only build the surrounding scene."
            )
        else:
            background_clause = (
                f"Place the {vt} on a COMPLETELY FLAT, UNIFORM, SOLID plain studio background in a single even "
                f"neutral light-grey colour so the subject stands out cleanly."
            )

    # Patch looks: the chosen (or default) background becomes the patch's own stitched fill; the
    # surface around the patch is always the fixed surround (denim) and runs edge to edge.
    if st.get("patch_surround"):
        from services.styles import PATCH_SURROUND
        background_clause = (
            f"PATCH ON {PATCH_SURROUND['label'].upper()}: the ENTIRE square image, edge to edge, is "
            f"{PATCH_SURROUND['clause']} (full-bleed: no border, frame, card, vignette or margin), and ONE "
            f"embroidered patch is sewn onto it, filling most of the frame. The patch's own stitched fill, "
            f"inside its raised merrowed border and behind the {vt}, is described next — read every 'frame', "
            f"'edge' and 'background' in that description as the inside of the patch, and render it all as "
            f"embroidery stitches: {background_clause} The {PATCH_SURROUND['label'].lower()} surround outside "
            f"the patch is never replaced by that fill."
        )

    # Line-art styles (Blueprint) draw outlines only, so paint colour / glass rules must not override them.
    line_art = bool(st.get("line_art"))
    paint_ref = ("its panel and shut lines (as outline line work only — do NOT reproduce the paint colour or "
                 "fill the body)," if line_art else "its panel and shut lines and surface forms (in the art style's own "
                 "single tone — do NOT reproduce the paint colour)," if one_colour else "its paint colour (including any two-tone),")
    keep_paint = ("draw it purely as outline line work with no paint colour" if line_art
                  else "render it entirely in the art style's own single tone" if one_colour
                  else "keep its true paint colour")

    # 1. EXACT VEHICLE / FIDELITY
    fidelity_clause = (
        f"Reproduce the SPECIFIC {vt} shown in the reference photo — NOT a generic {vt}: match its exact body "
        f"shape, proportions and stance, {paint_ref} and its distinctive details "
        f"such as wheel/rim design, spoiler or body kit, roof type (e.g. coupe vs convertible), grille and "
        f"headlight/taillight shapes. Faithfully render its real badges, decals, sponsor markings and livery "
        f"lettering. Do NOT add features it doesn't have or omit ones it clearly does. Render its surface in the "
        f"chosen ART STYLE, not as a photograph."
    )

    # 2. ART STYLE (from the selected style; pixel art is the default)
    style_clause = st["style_clause"]
    if "{LAYERS}" in style_clause:
        from services.styles import exploded_layers
        style_clause = style_clause.replace("{LAYERS}", exploded_layers(vt))
    typed_style = (style_prompt or "").strip()
    has_custom_desc = has_style_ref and bool((style_ref_desc or "").strip())
    use_ref_palette = (has_style_ref or bool(typed_style)) and str(palette_source).lower() == "reference"
    if has_custom_desc or typed_style:
        # Custom style: a concise style directive drives the look. It comes from the
        # reference image's vision description and/or a typed artist / art-movement
        # name. The reference image itself is NEVER sent to the image model, so no
        # content can leak. Framed as an artistic INTERPRETATION so the style leads.
        if use_ref_palette:
            palette_clause = (
                "PALETTE: let the chosen style's COLOUR PALETTE lead — you may recolour and reinterpret the "
                "vehicle's paint toward that palette so the whole piece feels unified, as long as it stays "
                "recognisably the same vehicle."
            )
        else:
            palette_clause = (
                "IMPORTANT: keep the vehicle's TRUE PAINT COLOUR from the photo — a black vehicle stays black, a red "
                "one stays red — do NOT recolour the bodywork to the style's palette; that palette may influence "
                "only the lighting, highlights, shadows and ambient tones, never the car's base colour."
            )
        directive = []
        if has_custom_desc:
            directive.append((style_ref_desc or "").strip())
        if typed_style:
            directive.append(
                f'Render it in the distinctive artistic style of "{typed_style}" — emulate that artist or art '
                f"movement's characteristic medium, brushwork or linework, colour treatment, texture and overall "
                f"aesthetic."
            )
        style_clause = (
            f"{' '.join(directive)} Reproduce this style's medium, brushwork/linework, texture, "
            f"shading and finish as faithfully as possible: render EVERY surface — even large flat body panels, "
            f"glass and ground — with visible, expressive strokes, marks and texture. NO smooth photographic "
            f"shading, NO glossy photo-real reflections and NO fine photographic detail, so the result is "
            f"unmistakably a hand-made illustration/painting and NOT a photograph or a filtered photo. {palette_clause}"
        )
    elif has_style_ref:
        # Fallback when the vision description failed: lean on the attached sample.
        style_clause = (
            "Reproduce the ARTISTIC STYLE of the reference sample ONLY — its medium, linework, brush or pencil "
            "texture, shading technique, colour-palette treatment and overall finish — so the result is clearly "
            "an illustration/painting, NOT a photograph. Do NOT copy or include ANY of its actual subjects, "
            "objects, scenery, logos, text or composition; keep the vehicle's real colours, proportions and "
            "form clearly readable."
        )

    # Dial the overall strength of the art effect (applies to presets AND custom).
    style_clause = f"{style_clause} {_style_strength_clause(style_strength)}"

    text_rule = st.get("text_rule", "no added text or captions")

    # 3. ANGLE & FACING
    angle_clause = _sprite_angle_clause(vt).strip()

    # 6. LICENSE PLATE (conditional on detection)
    if has_plate:
        if has_logo_image:
            logo_clause = (
                "At the LEFT end of the plate, like a registration seal, place the Art Garage logo EXACTLY as "
                "shown in the SECOND reference image provided (a little house/garage with a terracotta "
                "roof and roll-up door on a cream tile) — reproduce that logo faithfully, do not redesign it. "
            )
        else:
            logo_clause = (
                f"At the LEFT end of the plate, like a registration seal, place a small garage emblem — a little "
                f"house/garage with a terracotta roof (#E2744F) and a roll-up door on a cream tile, drawn in the "
                f"same {st['short']} style as the rest of the artwork. "
            )
        plate_clause = (
            f"The vehicle's real number plate becomes a fun branded Art Garage plate. KEEP the real plate's "
            f"outline, size, aspect ratio, shape and mounting position so it fits naturally (wide US plate, long "
            f"European plate, square/JDM plate or small motorcycle plate), but restyle its FACE: a cream / "
            f"off-white background (#FBEFD9) with a thin terracotta-orange border (#E2744F) and the bold text "
            f"\"ART GARAGE\" in that same terracotta-orange (#E2744F) with a dark brown outline (#4D3939), "
            f"stacked as \"ART\" over \"GARAGE\" when the plate is short or square. {logo_clause}Render this "
            f"plate in the same {st['short']} style as the rest of the artwork. NEVER show the real registration number."
        )
    else:
        plate_clause = (
            f"This {vt} has NO number plate in the reference photo — do NOT add, invent, attach or draw any "
            f"license plate, number plate, registration tag or Art Garage plate anywhere on it; leave it with "
            f"no plate at all."
        )

    # 8. GLASS & MIRRORS (highlights follow the chosen art style, not a fixed look)
    glass_mirror_clause = (
        f"Render the glass — windshield and windows — as stylised glass: tinted and reflective with highlights "
        f"in the same {st['short']} style and a subtle hint of interior (seats/dashboard) or sky reflection "
        f"showing through so it reads as real see-through glass, NOT flat opaque panels. Render the side mirrors "
        f"as solid body-coloured housings (at most a small reflective mirror face), NOT as tinted window glass."
    )
    if one_colour:
        glass_mirror_clause = (
            "Render the glass, mirrors and every body panel in the same single tone as the rest of the piece, "
            "shaped only by the medium's own lines, texture and relief."
        )
    if line_art:
        glass_mirror_clause = (
            "Draw the glass, mirrors and EVERY body panel as OUTLINE LINE WORK only — transparent to the drafting "
            "ground behind, with no solid fill, tint, paint colour or reflections."
        )

    # Rules ordered by priority (lower number = higher priority).
    if render_mode == "painted":
        # From-scratch painting: no photo is given to the model, so it paints the
        # vehicle from this written brief and the result reads as a genuine artwork
        # rather than a stylised photo. Works for presets and custom styles alike.
        veh_desc = str(car.get("photo_description") or car.get("vehicle_blurb") or "").strip()
        subject = f" Depict it accurately: {veh_desc}" if veh_desc else ""
        plate_line = (f"{plate_clause} " if has_plate else "")
        prompt = (
            f"Paint an original {st['noun']} — a hand-made, from-scratch artistic interpretation — of a "
            f"{descriptor}.{subject} Show it as a single {vt} in a flattering 3/4 front view, facing left, "
            f"with no people.\n\n"
            f"ART STYLE — paint it ENTIRELY in this style; a genuine from-scratch {st['noun']}, NOT a photograph "
            f"and NOT a filtered photo: {style_clause} Render every surface with visible, expressive strokes, "
            f"marks and texture; NO photographic detail and NO glossy photo-real reflections.\n"
            f"KEEP IT RECOGNISABLE as a {descriptor} — correct body type, proportions, grille, head/tail-light "
            f"shapes, wheels and stance, and {keep_paint}; do NOT morph it into a different model.\n"
            f"BACKGROUND: {background_clause}\n"
            f"{plate_line}HOUSEKEEPING: a single {vt} only, no watermark, {text_rule}, square 1:1 "
            f"composition filling the frame edge to edge.\n\n"
            f"ABOVE ALL: it must read as a hand-made {st['noun']} of this {descriptor}, clearly painted/drawn — "
            f"never a photograph."
        )
    elif has_style_ref:
        # Reference-image renders are an ARTISTIC INTERPRETATION: the STYLE leads and
        # the vehicle stays recognisable but is not reproduced photo-faithfully.
        prompt = (
            f"Create an ARTISTIC INTERPRETATION of this {vt} — a {descriptor} — as a {st['noun']}, using the "
            f"art style described below. This is an artistic interpretation, NOT a faithful photo reproduction. "
            f"Follow every rule below IN THIS PRIORITY ORDER (lower numbers matter most):\n"
            f"1. ART STYLE (most important): {style_clause}\n"
            f"2. RECOGNISABLE VEHICLE: keep it clearly recognisable as this {descriptor} — its body type, overall "
            f"shape, proportions and stance, its key identifying features (grille, head/tail-light shapes, "
            f"wheels, roof type) AND {keep_paint}. Do NOT morph it into a different vehicle. But do NOT "
            f"chase photographic accuracy of fine detail — let the art style reinterpret its surfaces and "
            f"textures with visible strokes and marks.\n"
            f"3. ANGLE & FACING: {angle_clause}\n"
            f"4. BACKGROUND: {background_clause}\n"
            f"5. FRAMING: {framing_clause}\n"
            f"6. LICENSE PLATE: {plate_clause}\n"
            f"7. NO PEOPLE: no people or humans anywhere — no drivers, passengers, pedestrians or bystanders; "
            f"leave the seats empty. Do NOT add or invent any animals that are not in the reference photo.\n"
            f"8. GLASS & MIRRORS: {glass_mirror_clause}\n"
            f"9. HOUSEKEEPING: a single vehicle only, no watermark, {text_rule}, framed as a SQUARE "
            f"1:1 composition filling the frame edge to edge with no letterbox bars.\n\n"
            f"ABOVE ALL: it must read as a hand-made artwork of this {descriptor} in the described style, facing "
            f"the SAME direction as the reference photo — prioritise the artistic style over photographic accuracy."
        )
    else:
        prompt = (
            f"Create a clean, high-definition {st['noun']} of this exact {vt} — a {descriptor}. "
            f"Follow every rule below IN THIS PRIORITY ORDER (lower numbers matter most; never let a later rule "
            f"break an earlier one):\n"
            f"1. EXACT VEHICLE: {fidelity_clause}\n"
            f"2. ART STYLE: {style_clause}\n"
            f"3. ANGLE & FACING: {angle_clause}\n"
            f"4. BACKGROUND: {background_clause}\n"
            f"5. FRAMING: {framing_clause}\n"
            f"6. LICENSE PLATE: {plate_clause}\n"
            f"7. NO PEOPLE: no people or humans anywhere — no drivers, passengers, pedestrians or bystanders; leave "
            f"the seats empty. Do NOT add or invent any animals that are not in the reference photo; only keep an "
            f"animal if one genuinely appears in the photo.\n"
            f"8. GLASS & MIRRORS: {glass_mirror_clause}\n"
            f"9. HOUSEKEEPING: a single vehicle only, no watermark, {text_rule}, framed as a SQUARE "
            f"1:1 composition filling the frame edge to edge with no letterbox bars.\n\n"
            f"ABOVE ALL: it must be THIS exact {descriptor}, rendered as {st['short']}, facing the "
            f"SAME direction as the reference photo."
        )
    if user_hint:
        # A free-text refinement the user typed when regenerating. It must never
        # override fidelity (rule 1) or turn the vehicle into something else.
        prompt = prompt.replace(
            "ABOVE ALL:",
            f"10. USER REFINEMENT (honour only where it does NOT conflict with rules 1-9 — never change "
            f"the vehicle's identity, make or model): {user_hint}\n\nABOVE ALL:",
        )
    return prompt, f"You are {st['persona']}."


async def generate_sprite(image_b64: str, car: dict, background: Optional[dict] = None,
                          card_meta: Optional[dict] = None, api_key: Optional[str] = None,
                          user_hint: Optional[str] = None, style: Optional[str] = None,
                          style_ref_b64: Optional[str] = None, render_mode: str = "faithful",
                          style_strength: Optional[int] = None, palette_source: str = "original",
                          style_prompt: Optional[str] = None, on_stage=None) -> Optional[dict]:
    from services.styles import DEFAULT_STYLE

    async def _stage(name):
        # Report pipeline progress so the client can show a real multi-step screen.
        # The callback may raise RenderCancelled to abort (user cancelled) — let it through.
        if on_stage:
            try:
                await on_stage(name)
            except RenderCancelled:
                raise
            except Exception:
                pass

    # A user-supplied STYLE reference image (one-off, never stored) describes the
    # look only — the image itself is never sent on, so no content can leak. A typed
    # artist / art-movement name is an alternative (or additional) custom directive.
    # "custom" style needs at least one of those, so fall back without either.
    has_style_ref = bool(style_ref_b64)
    typed_style = bool((style_prompt or "").strip())
    if style == "custom" and not has_style_ref and not typed_style:
        style = DEFAULT_STYLE
    painted = render_mode == "painted"
    has_plate = bool(sanitize_plate_boxes(car.get("plate_boxes")))
    from services.styles import resolve_style as _resolve
    if _resolve(style).get("locked_bg"):
        background = {"mode": "default"}
    bg = background or {"mode": "default"}

    # Describe the reference's artistic style in words first — the image model
    # follows a concrete textual style directive far more reliably than an
    # abstract "match the second image's style".
    style_ref_desc = None
    ref_scene_desc = None
    if has_style_ref:
        await _stage("reading_style")
        style_ref_desc = await describe_style_from_reference(style_ref_b64, api_key=api_key)
        # 'Scene from reference' background: describe the reference's SETTING too.
        if bg.get("mode") == "ref_scene":
            await _stage("reading_scene")
            ref_scene_desc = await describe_scene_from_reference(style_ref_b64, api_key=api_key)

    photo_scene_desc = None
    if painted and bg.get("mode") == "photo" and image_b64:
        await _stage("reading_scene")
        photo_scene_desc = await describe_scene_from_reference(image_b64, api_key=api_key)

    prompt, system = build_sprite_prompt(
        car, bg, style=style,
        has_plate=has_plate, user_hint=user_hint, has_style_ref=has_style_ref,
        style_ref_desc=style_ref_desc, render_mode=render_mode,
        style_strength=style_strength, palette_source=palette_source,
        ref_scene_desc=ref_scene_desc, style_prompt=style_prompt,
        photo_scene_desc=photo_scene_desc,
    )
    await _stage("painting")
    # In "faithful" mode the vehicle photo is the edit base. In "painted" mode we
    # send NO photo so the model paints the vehicle from the written brief (a true
    # from-scratch artwork, not a stylised photo). The style reference image is
    # never sent in either mode — only its textual look — so no content can leak.
    sprite_inputs = [] if painted else [(image_b64, _guess_mime(image_b64))]
    try:
        async with _AI_SEMAPHORE.slot():
            images = await generate_image(
                model_google=GOOGLE_IMAGE_MODEL,
                system=system,
                prompt=prompt,
                images=sprite_inputs,
                api_key=api_key,
            )
    except ImageBillingRequired:
        raise
    except Exception as e:
        logger.error(f"Sprite generation failed: {e}")
        problem = key_problem(e) if api_key else None
        if problem:
            raise UserKeyProblem(problem) from e
        return None
    if images:
        raw = images[0]
        await _stage("finishing")
        from services.styles import resolve_style as _rs
        _st = _rs(style)
        panel_tone = sprite_panel_tone(_st)
        fin_bg = background or {"mode": "default"}
        if _st.get("patch_surround"):  # the frame's edge is always the surround, so pad with it
            fin_bg = {**fin_bg, "mode": "default"}
        result = await asyncio.to_thread(finalize_sprite, raw, background=fin_bg,
                                         card_meta=card_meta, panel_tone=panel_tone)
        if result and result.get("sprite"):
            await require_safe_artwork(result["sprite"])
        return result
    logger.error("Sprite gen returned no image.")
    return None


def sprite_panel_tone(st):
    """Which inset "poster" panel finalize_sprite trims for a style: dark-default styles, the white
    locked-background style, and full-bleed paper/wood/bone/stone backdrops (trim_panel: by swatch)."""
    swatch = (st.get("default_bg") or {}).get("swatch", "#FFFFFF").lstrip("#")
    lum = sum(int(swatch[i:i + 2], 16) for i in (0, 2, 4)) / 3
    if lum < 60:
        return "dark"
    if st.get("locked_bg") and lum > 235:
        return "light"
    return "#" + swatch if st.get("trim_panel") else None


VEHICLE_INFO_TIMEOUT_S = 25  # the info page gives up at 30s


# Body styles the encyclopedia stores for "Similar vehicles" (asked for in the same info call).
BODY_STYLES = ("coupe", "sedan", "hatchback", "wagon", "convertible", "roadster", "suv", "crossover", "pickup",
               "van", "minivan", "truck", "bus", "motorcycle", "scooter", "aircraft", "boat", "train", "other")
BODY_STYLE_CLAUSE = (
    " Also include 'body_style': the body style of the (real) vehicle, exactly one of: "
    + ", ".join(BODY_STYLES) + "."
)


def parse_body_style(value) -> str:
    """The AI's body_style if it is one of BODY_STYLES (case/space-insensitive), else ''."""
    v = str(value or "").strip().lower().replace(" ", "").replace("-", "")
    return v if v in BODY_STYLES else ""


def _truthy(v) -> bool:
    return v is True or str(v).strip().lower() in ("true", "yes", "1")


async def generate_vehicle_info(make: str, model: str, year: str, vtype: str,
                                trim: str = "", generation: str = "", year_range: str = "",
                                api_key: Optional[str] = None, kind: str = "") -> dict:
    is_diecast = kind in ("toy", "toy_fictional")

    yr = f" ({year})" if year else ""
    trim_str = f" {trim.strip()}" if trim and trim.strip() else ""
    gen_bits = " · ".join(b for b in [generation.strip(), year_range.strip()] if b and b.strip())

    if is_diecast:
        system_message = (
            "You are a diecast/scale-model toy car encyclopedia and collecting expert. Provide "
            "accurate, concise, factual reference information about diecast toy versions of real "
            "vehicles — NOT about the real vehicle's own performance or history. Respond ONLY with "
            "strict JSON."
        )
        gen_clause = (
            f"The real vehicle this casting depicts is the {gen_bits} generation/production range. "
            if gen_bits else ""
        )
        prompt = (
            f"Provide reference information about DIECAST TOY/SCALE-MODEL versions of this vehicle: "
            f"{make} {model}{trim_str}{yr}. {gen_clause}"
            "Focus ENTIRELY on the toy/collectible side — which diecast manufacturers have produced "
            "castings of this vehicle (e.g. Hot Wheels, Matchbox, Maisto, Greenlight, Johnny Lightning, "
            "Auto World, Tomica, Majorette, M2 Machines, as applicable), when diecast versions first "
            "appeared, notable or famous releases, and collecting culture around this vehicle. Do NOT "
            "describe the real vehicle's own horsepower, top speed, or driving performance. "
            + ("This toy depicts a FICTIONAL vehicle from a film, TV show, game or comic: ALSO cover the "
               "fictional vehicle itself — its franchise and first appearance, its role in the story and, if "
               "it is built from a real model, that base vehicle — with a 'Franchise' and a 'First Appearance' "
               "spec, at least one sentence of the summary and one fun fact about it. "
               if kind == "toy_fictional" else "")
            + 
            "Respond ONLY with a JSON object with exactly these keys: "
            "'specs' (array of 5-8 objects, each {\"label\": <short label>, \"value\": <short value>, \"estimated\": <true|false>}, "
            "about the DIECAST TOY, not the real vehicle. Prefer: Common Scales (e.g. '1:64, 1:18'), "
            "Material (e.g. 'Diecast metal body, plastic base'), Notable Manufacturers, Typical Length "
            "(toy dimensions, e.g. '3 in (1:64 scale)'), First Known Release (approx. year), Country of "
            "Manufacture, Collector Value Range (typical secondary-market range, common vs. rare "
            "variants), Notable Variants (e.g. Treasure Hunt, Super Treasure Hunt, chase, error casting). "
            "Keep values short, e.g. '1:64, 1:18', '$2-$5 (common), $50+ (rare)'), "
            "'summary' (ONE encyclopedic paragraph of about 4-6 sentences, Wikipedia-style, about the "
            "DIECAST COLLECTING history of this vehicle: which toy lines have made it, when, and its "
            "standing among collectors — NOT the real car's own history or specs), "
            "'fun_facts' (array of 2-3 short, genuinely interesting facts about diecast versions of this "
            "vehicle or its toy line — NOT facts about the real vehicle), "
            "'year_range' (the production year range of the SPECIFIC generation of the REAL vehicle this "
            "casting depicts, formatted as 'START-END' e.g. '2015-2020'; use 'START-present' if still in "
            "production; a single model year is fine if that's all that applies), "
            "'generation' (a SHORT generation label for that same real-vehicle range when well-known — "
            "e.g. '14th generation', 'Mk4', 'C8', 'W205', 'NA', 'F-body'; empty string \"\" if none). "
            "If uncertain about a diecast spec, give a reasonable typical estimate rather than omitting "
            "it, and set its 'estimated' to true; set 'estimated' to false only for well-documented facts. "
            "Do not include markdown or any text outside the JSON."
        )
    elif kind == "fictional":
        system_message = (
            "You are a film, TV and game vehicle encyclopedia expert. Provide accurate, concise, factual "
            "reference information about famous fictional vehicles and their real-world builds. Respond "
            "ONLY with strict JSON."
        )
        prompt = (
            f"Provide reference information about this FICTIONAL vehicle: {make} {model}{trim_str}{yr}. "
            f"{('Production range of the real base vehicle: ' + gen_bits + '. ') if gen_bits else ''}"
            "If the make/model is a real production vehicle, the trim names the fictional version built "
            "from it (e.g. Dodge Charger 'General Lee'). Focus on the fictional vehicle: its franchise and "
            "first appearance, role in the story, the real base vehicle (if any), who built the screen "
            "vehicles, how many were made, surviving originals and the replica scene. "
            "Respond ONLY with a JSON object with exactly these keys: "
            "'specs' (array of 5-8 objects, each {\"label\": <short label>, \"value\": <short value>, \"estimated\": <true|false>}; "
            "prefer: Franchise, First Appearance, Base Vehicle, Built By, Number Built, Notable Features, "
            "Surviving Originals), "
            "'summary' (ONE encyclopedic paragraph of about 4-6 sentences, Wikipedia-style), "
            "'fun_facts' (array of 2-3 short, genuinely interesting facts), "
            "'year_range' (the real base vehicle's production range formatted 'START-END', or the years the "
            "fictional vehicle appeared on screen if it has no real base), "
            "'generation' (a SHORT label such as the film or series era, or empty string \"\"). "
            "Do not invent specifics you are unsure of; set a spec's 'estimated' to true when its value is "
            "an approximation rather than a documented fact. Do not include markdown or any text outside the JSON."
        )
    else:
        system_message = (
            "You are an automotive and vehicle encyclopedia covering ALL vehicle types "
            "(cars, motorcycles, trucks, airplanes, boats, trains, tractors, etc.). Provide "
            "accurate, concise, factual reference information. Respond ONLY with strict JSON."
        )
        gen_clause = (
            f"Focus specifically on the {gen_bits} generation/production range of this {vtype.lower()}. "
            f"Base ALL specs, the summary and the facts on THIS specific generation"
            f"{' and ' + trim.strip() + ' trim' if trim and trim.strip() else ''}, "
            f"NOT the model's other generations or trims. "
            if gen_bits else
            (f"Base the specs and summary on the {trim.strip()} trim where it matters. " if trim and trim.strip() else "")
        )
        prompt = (
            f"Provide reference information about this {vtype.lower()}: {make} {model}{trim_str}{yr}. "
            f"{gen_clause}"
            "Respond ONLY with a JSON object with exactly these keys: "
            "'specs' (array of 5-8 objects, each {\"label\": <short label>, \"value\": <short value>, \"estimated\": <true|false>}, "
            "of the most relevant technical specifications for this kind of vehicle. For cars prefer: "
            "Horsepower, Top speed, 0-60 mph, Price (MSRP range), Engine, Drivetrain, Fuel economy or Range, "
            "Country of origin, Production years. Adapt sensibly for other vehicle types "
            "(e.g. aircraft: cruise speed, range, passenger capacity, engines; boats: length, top speed, capacity). "
            "Keep values short, e.g. '400 hp', '155 mph', '3.9 s', '$45,000-$60,000'), "
            "'summary' (ONE encyclopedic paragraph of about 4-6 sentences, Wikipedia-style: what it is, brief "
            "history, notable traits, and current status), "
            "'fun_facts' (array of 2-3 short, genuinely interesting facts, each a single sentence), "
            "'year_range' (the production year range of the SPECIFIC generation / model-year range that the "
            "queried vehicle belongs to, formatted as 'START-END' e.g. '2015-2020'; use 'START-present' if it "
            "is still in production; if it is a single model year, use just that year. When a year is provided "
            "above, base the range on the generation containing that year), "
            "'generation' (a SHORT generation label for that same range when the model has well-known "
            "generations — e.g. '14th generation', 'Mk4', 'C8', 'W205', 'NA', 'F-body'; use an empty string "
            "\"\" when the model has no distinct named/numbered generation). "
            "If uncertain about a spec, give a reasonable typical estimate rather than omitting it, and set "
            "its 'estimated' to true; set 'estimated' to false only for well-documented facts. "
            "Do not include markdown or any text outside the JSON."
        )
    resp = await generate_text(
        model_google=GOOGLE_TEXT_MODEL,
        system=system_message,
        prompt=prompt + BODY_STYLE_CLAUSE,
        temperature=0.2,
        json_mode=True,
        api_key=api_key,
        timeout=VEHICLE_INFO_TIMEOUT_S,
    )
    data = extract_json(resp if isinstance(resp, str) else str(resp))
    specs = data.get("specs") or []
    # Entries without the flag (older cache) are treated as known facts.
    clean_specs = [
        {"label": str(s.get("label", "")).strip(), "value": str(s.get("value", "")).strip(),
         **({"estimated": True} if _truthy(s.get("estimated")) else {})}
        for s in specs
        if isinstance(s, dict) and s.get("label") and s.get("value")
    ]
    facts = [str(f).strip() for f in (data.get("fun_facts") or []) if str(f).strip()]
    return {
        "specs": clean_specs,
        "summary": str(data.get("summary", "")).strip(),
        "fun_facts": facts[:3],
        "year_range": str(data.get("year_range", "")).strip(),
        "generation": str(data.get("generation", "")).strip(),
        "body_style": parse_body_style(data.get("body_style")),
    }


async def generate_vehicle_blurb(clean_b64: str, car: dict, api_key: Optional[str] = None) -> str:
    """A short paragraph about THE SPECIFIC pictured vehicle (not the make/model
    in general, and not the background). Independent of generate_vehicle_info."""
    system_message = (
        "You are a vehicle-spotting enthusiast who writes short, vivid descriptions of the "
        "SPECIFIC vehicle shown in a photo. You describe only the vehicle itself, never its "
        "surroundings."
    )

    descriptor = f"{car.get('year','')} {car.get('color','')} {car.get('make','')} {car.get('model','')}".strip()
    prompt = (
        f"This photo shows a {descriptor}. Write a TIGHT description of THIS SPECIFIC vehicle in AT MOST "
        "1-2 short sentences that NAMES the make and model and calls out its most distinctive "
        "characteristics as it appears in the photo — its paint color and finish, body style and stance, "
        "wheels, and any standout trim or visible modifications. Do not exceed two sentences. Focus ONLY "
        "on the vehicle itself. Do NOT mention or describe the "
        "background, surroundings, location, setting, weather, lighting, people, or the photograph "
        "itself, and do NOT describe the camera angle, framing, crop, zoom, or that it is a photo/shot, "
        "and do NOT infer or mention any country, location, or registration from the license plate or badges. "
        "Reflect the specific generation / model-year shown and its era-appropriate styling; do NOT "
        "generalize across the model's other generations. "
        "Return only the plain paragraph text — no markdown, headings, labels, or quotes."
    )
    try:
        blurb_img = await asyncio.to_thread(downscale_for_llm, clean_b64)
        resp = await generate_text(
            model_google=GOOGLE_TEXT_MODEL,
            system=system_message,
            prompt=prompt,
            images=[(blurb_img, "image/jpeg")],
            api_key=api_key,
        )
    except Exception as e:
        logger.error(f"Vehicle blurb generation failed: {e}")
        return ""
    text = (resp if isinstance(resp, str) else str(resp)).strip()
    return text.strip('"').strip()


async def generate_background_prompt(style_label: str, api_key: Optional[str] = None) -> str:
    """Invent a fresh, vivid BACKGROUND scene description grounded in the chosen
    art style, to pre-fill the Custom background box. Describes only the setting,
    never the vehicle. Uses the member's own Gemini key (no owner-key fallback)."""
    generic = not style_label or style_label.lower() in ("custom", "")
    anchor = "the chosen art style" if generic else f"the '{style_label}' art style"
    system_message = (
        "You invent concise, vivid BACKGROUND scene descriptions for AI vehicle artwork. "
        "You describe ONLY the setting, scene and mood behind the subject — never the vehicle itself."
    )
    prompt = (
        f"Invent ONE fresh, imaginative background scene for a piece of vehicle artwork rendered in {anchor}. "
        "Ground the scene's setting, colour palette and mood in that art style's aesthetic. "
        "Describe ONLY the background/environment — never the vehicle. Keep it to a single vivid phrase or "
        "sentence UNDER 160 characters, suitable to type into a 'describe your background' box. Keep it "
        "safe-for-work and free of real brands, logos, readable text, or identifiable people. "
        "Return ONLY the plain description — no quotes, labels or markdown."
    )
    resp = await generate_text(
        model_google=GOOGLE_TEXT_MODEL,
        system=system_message,
        prompt=prompt,
        temperature=1.0,
        api_key=api_key,
    )
    text = (resp if isinstance(resp, str) else str(resp)).strip().strip('"').strip()
    return text[:200]
