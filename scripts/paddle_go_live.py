"""One-shot: create the LIVE Paddle catalog (2 products + 4 prices) mirroring
sandbox, plus a live webhook notification destination. Reads the live API key
from backend/.env (never hardcoded), writes the new live IDs + webhook signing
secret back into backend/.env. Does NOT print the signing secret.

Idempotent-ish: skips product/price creation if products with the same names
already exist in the live catalog."""
import os, sys, json
import httpx
from dotenv import load_dotenv, set_key

ENV_PATH = "/app/backend/.env"
load_dotenv(ENV_PATH)
BASE = os.environ["PADDLE_API_BASE"]
KEY = os.environ["PADDLE_API_KEY"]
H = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

WEBHOOK_URL = "https://pixelgarage.net/api/webhook/paddle"
EVENTS = ["transaction.completed", "subscription.canceled", "adjustment.created", "adjustment.updated"]

# Source (sandbox) definition to mirror.
PRODUCTS = {
    "pro": {"name": "PixelGarage Pro", "tax_category": "standard"},
    "supporter": {"name": "PixelGarage Supporter", "tax_category": "standard"},
}
PRICES = [
    ("pro", "month", "599", "PixelGarage Pro — Monthly"),
    ("pro", "year", "5990", "PixelGarage Pro — Yearly"),
    ("supporter", "month", "999", "PixelGarage Supporter — Monthly"),
    ("supporter", "year", "9990", "PixelGarage Supporter — Yearly"),
]


def die(msg, resp=None):
    print("FATAL:", msg)
    if resp is not None:
        print("  status", resp.status_code, resp.text[:600])
    sys.exit(1)


def main():
    assert BASE == "https://api.paddle.com", f"Expected live base, got {BASE}"
    assert KEY.startswith("pdl_live_"), "Expected a live API key"
    c = httpx.Client(base_url=BASE, headers=H, timeout=40)

    # 0) auth smoke test
    r = c.get("/event-types")
    if r.status_code != 200:
        die("live auth failed (/event-types)", r)
    print("[ok] live auth")

    # 1) products — reuse if already present by name
    existing = {}
    r = c.get("/products", params={"per_page": 200, "status": "active"})
    if r.status_code == 200:
        for p in r.json()["data"]:
            existing[p["name"]] = p["id"]
    prod_ids = {}
    for key, spec in PRODUCTS.items():
        if spec["name"] in existing:
            prod_ids[key] = existing[spec["name"]]
            print(f"[skip] product exists {spec['name']} -> {prod_ids[key]}")
            continue
        r = c.post("/products", json={"name": spec["name"], "tax_category": spec["tax_category"], "type": "standard"})
        if r.status_code not in (200, 201):
            die(f"create product {spec['name']}", r)
        prod_ids[key] = r.json()["data"]["id"]
        print(f"[new] product {spec['name']} -> {prod_ids[key]}")

    # 2) prices — reuse if a price with same name already exists
    existing_prices = {}
    r = c.get("/prices", params={"per_page": 200, "status": "active"})
    if r.status_code == 200:
        for p in r.json()["data"]:
            if p.get("name"):
                existing_prices[p["name"]] = p["id"]
    price_ids = {}
    for prod_key, period, amount, name in PRICES:
        if name in existing_prices:
            price_ids[(prod_key, period)] = existing_prices[name]
            print(f"[skip] price exists {name} -> {existing_prices[name]}")
            continue
        payload = {
            "product_id": prod_ids[prod_key],
            "description": name,
            "name": name,
            "type": "standard",
            "tax_mode": "account_setting",
            "unit_price": {"amount": amount, "currency_code": "USD"},
            "billing_cycle": {"interval": period, "frequency": 1},
            "quantity": {"minimum": 1, "maximum": 100},
        }
        r = c.post("/prices", json=payload)
        if r.status_code not in (200, 201):
            die(f"create price {name}", r)
        price_ids[(prod_key, period)] = r.json()["data"]["id"]
        print(f"[new] price {name} -> {price_ids[(prod_key, period)]}")

    # 3) notification destination — reuse if same URL already configured
    secret = None
    r = c.get("/notification-settings", params={"per_page": 200})
    if r.status_code == 200:
        for n in r.json().get("data", []):
            if n.get("destination") == WEBHOOK_URL:
                print(f"[skip] webhook destination exists {n['id']} (secret unchanged)")
                secret = "__EXISTING__"
                break
    if secret is None:
        payload = {
            "description": "PixelGarage production webhook",
            "type": "url",
            "destination": WEBHOOK_URL,
            "subscribed_events": EVENTS,
            "api_version": 1,
            "active": True,
        }
        r = c.post("/notification-settings", json=payload)
        if r.status_code not in (200, 201):
            die("create notification destination", r)
        d = r.json()["data"]
        secret = d.get("endpoint_secret_key")
        print(f"[new] webhook destination {d['id']} -> {WEBHOOK_URL} events={EVENTS}")

    # 4) persist live IDs + secret into .env (no secret printed)
    set_key(ENV_PATH, "PADDLE_PRO_PRODUCT_ID", prod_ids["pro"], quote_mode="never")
    set_key(ENV_PATH, "PADDLE_SUPPORTER_PRODUCT_ID", prod_ids["supporter"], quote_mode="never")
    set_key(ENV_PATH, "PADDLE_PRO_MONTH_PRICE_ID", price_ids[("pro", "month")], quote_mode="never")
    set_key(ENV_PATH, "PADDLE_PRO_YEAR_PRICE_ID", price_ids[("pro", "year")], quote_mode="never")
    set_key(ENV_PATH, "PADDLE_SUPPORTER_MONTH_PRICE_ID", price_ids[("supporter", "month")], quote_mode="never")
    set_key(ENV_PATH, "PADDLE_SUPPORTER_YEAR_PRICE_ID", price_ids[("supporter", "year")], quote_mode="never")
    if secret and secret != "__EXISTING__":
        set_key(ENV_PATH, "PADDLE_WEBHOOK_SECRET", secret, quote_mode="never")
        print("[ok] webhook signing secret written to backend/.env")
    elif secret == "__EXISTING__":
        print("[warn] reused existing webhook destination — its secret was NOT changed. If you don't have it, delete the destination in the dashboard and re-run.")

    # 5) mapping report (non-secret)
    print("\n=== SANDBOX -> LIVE ID MAPPING ===")
    print(json.dumps({
        "products": prod_ids,
        "prices": {f"{k[0]}_{k[1]}": v for k, v in price_ids.items()},
    }, indent=2))


if __name__ == "__main__":
    main()
