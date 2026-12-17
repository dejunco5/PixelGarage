import uuid
import re
from datetime import datetime, timezone
from typing import List, Optional, Literal, Dict

from pydantic import BaseModel, Field, EmailStr, field_validator, model_validator

from services.vehicle_types import CANONICAL_TYPES


def _validate_web_url(v: Optional[str]) -> Optional[str]:
    """Allow only http(s) links. Prepend https:// for scheme-less input; reject
    other schemes (javascript:, data:, vbscript:, file:, etc.) to prevent
    malicious links from being stored and rendered to other users."""
    if v is None:
        return None
    v = v.strip()
    if not v:
        return None
    low = v.lower()
    if "://" in low:
        scheme = low.split("://", 1)[0]
        if scheme not in ("http", "https"):
            raise ValueError("URL must start with http:// or https://")
        return v
    # No "://" — reject opaque schemes like "javascript:..." (dot-free scheme
    # before a colon); otherwise treat as a scheme-less host and prepend https.
    if re.match(r"^[a-z][a-z0-9+\-]*:", low):
        raise ValueError("URL must start with http:// or https://")
    return f"https://{v}"


class RecognizeRequest(BaseModel):
    """Scan options sent as the JSON `payload` part of /recognize/upload (the photo is the file part)."""
    lat: Optional[float] = None
    lng: Optional[float] = None
    location_precision: Optional[str] = "exact"  # "exact" | "obscured"
    background: Optional[dict] = None  # sprite background chosen at scan time
    style: Optional[str] = None  # art style chosen at scan time (default: pixel_art)
    make_sprite: bool = True  # False = identify + save the photo only (no image AI call)
    spotted_at: Optional[str] = None  # user-chosen spot datetime (ISO); display-only


def normalize_spotted_at(value):
    """Validate a user-supplied spot datetime (ISO string). Returns an ISO UTC
    string, or None when absent, unparseable, or in the future."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    if dt > datetime.now(timezone.utc):
        return None
    return dt.astimezone(timezone.utc).isoformat()


class CarRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    user_name: Optional[str] = None
    user_picture: Optional[str] = None
    user_avatar_frame: Optional[str] = None
    vehicle_type: Optional[str] = "Car"
    is_toy: bool = False  # toy / diecast / scale model of a vehicle (vehicle_type = what it depicts)
    is_fictional: bool = False  # physical replica/prop of a film, TV or game vehicle
    visibility: Optional[str] = "public"  # public | private (hidden from listings; link still works)
    make: str
    model: str
    trim: Optional[str] = None  # variant/trim level (e.g. "GT", "Dark Horse", "Raptor")
    year: Optional[str] = None
    color: Optional[str] = None
    livery: Optional[str] = None  # distinct branded livery/wrap (e.g. "U-Haul", "FedEx")
    traits: Optional[List[str]] = None  # user-selected vehicle "Traits" (character tags)
    body_type: Optional[str] = None
    confidence: Optional[str] = None
    description: Optional[str] = None
    vehicle_blurb: Optional[str] = None  # AI paragraph about the specific scanned vehicle (info page only)
    year_range: Optional[str] = None  # production range of this vehicle's generation (e.g. "1965-1973")
    generation: Optional[str] = None  # short generation label (e.g. "1st generation", "S650")
    hint: Optional[str] = None  # friendly guidance shown when a scan is rejected
    original_image: str  # data URL
    sprite_image: Optional[str] = None  # data URL / media ref — the AI sprite on its neutral background
    sprite_status: Optional[str] = None  # ok | skipped | needs_billing | key_problem | failed (None = not attempted / legacy)
    sprite_stage: Optional[str] = None  # live render phase: preparing|reading_style|reading_scene|painting|finishing
    scanned: bool = True  # False = details entered by hand (not identified by AI)
    sprite_error: Optional[str] = None  # user-facing reason when sprite_status == "key_problem"
    bg_mode: Optional[str] = "default"  # sprite background chosen at scan: default|color|gradient|scene
    bg_setting: Optional[str] = None  # scene setting preset key (when bg_mode=="scene")
    bg_vibe: Optional[str] = None  # scene vibe preset key (when bg_mode=="scene")
    art_style: Optional[str] = "pixel_art"  # art style the artwork was rendered in
    rarity_score: Optional[int] = None  # AI real-world rarity 0-100 (None = never AI-rated); tier derived from this
    rarity_reason: Optional[str] = None  # AI one-line justification for the rarity score
    lat: Optional[float] = None
    lng: Optional[float] = None
    location_precision: Optional[str] = None
    place_name: Optional[str] = None  # "City, ST" looked up once at save (shown on cards; "near …" when obscured)
    collected: bool = False  # only collected scans appear in garage/feed/map
    owned: bool = False  # user marks vehicles they personally own
    notes: Optional[str] = None  # owner notes; visible to whoever can see the vehicle
    reactions: Optional[dict] = None
    my_reaction: Optional[str] = None
    comment_count: Optional[int] = None
    has_encyclopedia: Optional[bool] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    # User-chosen "spotted" date/time (from photo metadata or manual entry). Used
    # for display and the "spotted" sorts. None = use created_at.
    spotted_at: Optional[str] = None
    # Sort key for "Recently spotted": spotted_at, else created_at (always set).
    spot_sort_at: Optional[str] = None

    @model_validator(mode="after")
    def _fill_spot_sort(self):
        if not self.spot_sort_at:
            self.spot_sort_at = self.spotted_at or self.created_at
        return self


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=60)
    accepted_terms: bool = False


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class VehicleInfoRequest(BaseModel):
    make: str
    model: str
    year: Optional[str] = None
    vehicle_type: Optional[str] = "Car"
    is_toy: bool = False
    is_fictional: bool = False
    trim: Optional[str] = None
    generation: Optional[str] = None
    year_range: Optional[str] = None


class DreamCar(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None


class HomeLocation(BaseModel):
    name: str
    lat: Optional[float] = None
    lng: Optional[float] = None


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=60)
    picture: Optional[str] = None  # avatar path (/avatars/..) or base64 data URL
    avatar_frame: Optional[str] = Field(default=None, max_length=20)
    bio: Optional[str] = Field(default=None, max_length=250)
    dream_car: Optional[DreamCar] = None
    dream_ride: Optional[str] = Field(default=None, max_length=60)
    home_location: Optional[HomeLocation] = None
    email: Optional[EmailStr] = None
    current_password: Optional[str] = None


class GeminiKeyUpdate(BaseModel):
    api_key: str = Field(min_length=1, max_length=200)


class CheckoutRequest(BaseModel):
    package_id: str
    origin_url: str
    amount: Optional[float] = None  # custom amount (Supporter only); server-validated >= minimum


class MembershipRenewal(BaseModel):
    renew: bool


class ChangePlanRequest(BaseModel):
    price_id: str


class TimezoneUpdate(BaseModel):
    timezone: str = Field(min_length=1, max_length=64)
    manual: bool = False
    reset: bool = False


class SettingsUpdate(BaseModel):
    reducedMotion: Optional[bool] = None
    defaultMedia: Optional[Literal["sprite", "photo"]] = None
    defaultPrecision: Optional[Literal["exact", "obscured"]] = None
    distanceUnit: Optional[Literal["km", "mi"]] = None
    tempUnit: Optional[Literal["C", "F"]] = None
    locationEnabled: Optional[bool] = None
    autoSaveLivePhotos: Optional[bool] = None
    theme: Optional[Literal[
        "sunny", "mint", "coastal", "blossom", "paper",
        "midnight", "deepsea", "terminal", "campfire", "crimson",
        "light", "dark",
        "neon", "pitlane", "blueprint", "trailblazer", "noir", "gameboy", "toybox",
    ]] = None
    lightTheme: Optional[Literal[
        "sunny", "mint", "coastal", "blossom", "paper",
        "pitlane", "trailblazer", "gameboy", "toybox",
    ]] = None
    notifPrefs: Optional[Dict[str, bool]] = None
    darkTheme: Optional[Literal[
        "midnight", "deepsea", "terminal", "campfire", "crimson",
        "neon", "blueprint", "noir",
    ]] = None
    autoTheme: Optional[bool] = None
    emailDigest: Optional[Literal["off", "daily", "weekly"]] = None
    showHomeOnProfile: Optional[bool] = None
    profileVisibility: Optional[Literal["public", "private"]] = None

    @field_validator("notifPrefs")
    @classmethod
    def _clean_notif_prefs(cls, v):
        # Allowlist the notification-category keys so arbitrary (incl. dotted /
        # $-prefixed) keys can't be merged into the user's stored preferences.
        if v is None:
            return v
        allowed = {"reactions", "comments", "follows", "spotlight", "leaderboard",
                   "badges", "quests", "streaks", "digest", "pro", "appUpdates", "events"}
        return {k: bool(val) for k, val in v.items() if k in allowed}


class NotesUpdate(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=1000)
    traits: Optional[List[str]] = None


class RouteNotesUpdate(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=500)
    tags: Optional[List[str]] = None


class RouteVisibilityUpdate(BaseModel):
    visibility: Literal["public", "private"]


VehicleVisibility = Literal["public", "private"]  # private = hidden from listings, link works


class CollectRequest(BaseModel):
    owned: bool = False
    visibility: VehicleVisibility = "public"
    notes: Optional[str] = Field(default=None, max_length=1000)
    traits: Optional[List[str]] = None
    # Optional quick corrections made on the result screen before collecting.
    make: Optional[str] = Field(default=None, max_length=60)
    model: Optional[str] = Field(default=None, max_length=80)
    year: Optional[str] = Field(default=None, max_length=12)
    color: Optional[str] = Field(default=None, max_length=40)
    trim: Optional[str] = Field(default=None, max_length=60)
    vehicle_type: Optional[str] = Field(default=None, max_length=40)
    is_toy: Optional[bool] = None
    is_fictional: Optional[bool] = None


class DetailsUpdate(BaseModel):
    vehicle_type: Optional[str] = Field(default=None, max_length=40)
    is_toy: Optional[bool] = None
    is_fictional: Optional[bool] = None
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[str] = None
    color: Optional[str] = None
    trim: Optional[str] = None


class SpriteRegenRequest(BaseModel):
    background: Optional[dict] = None
    style: Optional[str] = None  # redraw in a different art style (default: keep current)
    hint: Optional[str] = Field(default=None, max_length=300)
    style_ref: Optional[str] = None  # one-off data URL / base64: user style reference (not stored)
    style_prompt: Optional[str] = Field(default=None, max_length=120)  # custom: typed artist / art-movement name (not stored)
    render_mode: Optional[str] = None  # "faithful" (edit the photo) | "painted" (paint from scratch)
    style_strength: Optional[int] = Field(default=None, ge=0, le=100)  # how heavily the art style is applied
    palette_source: Optional[str] = None  # custom only: "original" (keep paint) | "reference" (use ref palette)


class OwnedUpdate(BaseModel):
    owned: bool


class VehicleVisibilityUpdate(BaseModel):
    visibility: VehicleVisibility


class RoutePoint(BaseModel):
    lat: float
    lng: float


class RouteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=500)
    points: List[RoutePoint] = Field(min_length=2)
    duration_sec: Optional[int] = None
    source: Literal["live", "manual", "gpx"] = "live"
    vehicle_id: Optional[str] = None
    visibility: Literal["public", "private"] = "private"
    driven_at: Optional[str] = None
    driven_local_hour: Optional[int] = Field(default=None, ge=0, le=23)
    tags: Optional[List[str]] = None


EventType = Literal["Cars & Coffee", "Show", "Meet", "Track Day", "Auction", "Cruise", "Bike Night", "Group Ride", "Off-Road", "Fly-In", "On the Water", "Rally", "Other"]
RecurrenceFreq = Literal["none", "daily", "weekly", "biweekly", "monthly"]


class EventLocation(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    lat: float
    lng: float
    address: Optional[str] = Field(default=None, max_length=250)  # optional exact street address
    precision: Optional[Literal["exact", "obscured"]] = "exact"


class EventCreate(BaseModel):
    title: str = Field(min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=1500)
    type: EventType = "Meet"
    location: EventLocation
    start_at: str  # ISO datetime
    end_at: Optional[str] = None
    url: Optional[str] = Field(default=None, max_length=300)
    cover_image: Optional[str] = None  # data URL or hosted path
    recurrence: RecurrenceFreq = "none"
    recurrence_until: Optional[str] = None  # ISO date/datetime the series stops repeating
    visibility: Literal["public", "private"] = "public"  # private = link only

    _v_url = field_validator("url")(_validate_web_url)


class EventRecap(BaseModel):
    note: Optional[str] = Field(default="", max_length=280)
    photo_ids: List[str] = Field(default_factory=list)


class EventUpdate(BaseModel):
    visibility: Optional[Literal["public", "private"]] = None
    title: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=1500)
    type: Optional[EventType] = None
    location: Optional[EventLocation] = None
    start_at: Optional[str] = None
    end_at: Optional[str] = None
    url: Optional[str] = Field(default=None, max_length=300)
    cover_image: Optional[str] = None
    recurrence: Optional[RecurrenceFreq] = None
    recurrence_until: Optional[str] = None

    _v_url = field_validator("url")(_validate_web_url)


def _validate_vehicle_type(v: Optional[str]) -> Optional[str]:
    if v is not None and v not in CANONICAL_TYPES:
        raise ValueError(f"vehicle_type must be one of {', '.join(CANONICAL_TYPES)}")
    return v


class NewsSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    url: str = Field(min_length=4, max_length=300)
    vehicle_type: str = "Car"

    _v_url = field_validator("url")(_validate_web_url)
    _v_type = field_validator("vehicle_type")(_validate_vehicle_type)


class NewsSourceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=60)
    url: Optional[str] = Field(default=None, min_length=4, max_length=300)
    enabled: Optional[bool] = None
    vehicle_type: Optional[str] = None

    _v_url = field_validator("url")(_validate_web_url)
    _v_type = field_validator("vehicle_type")(_validate_vehicle_type)


class EventReport(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


class ReportCreate(BaseModel):
    target_type: Literal["vehicle", "route", "event", "event_photo", "comment"]
    target_id: str
    reason: Optional[str] = Field(default=None, max_length=500)


class ReportClear(BaseModel):
    target_type: Literal["vehicle", "route", "event", "event_photo", "comment"]
    target_id: str


class EventStatusUpdate(BaseModel):
    id: str
    status: Literal["active", "hidden", "cancelled"]


class EventCheckin(BaseModel):
    lat: Optional[float] = None
    lng: Optional[float] = None
