import os
import base64
import uuid
import pytest
import requests

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')

# Test credentials come strictly from the environment (no plaintext secrets in source).
# DEMO_* target a purged demo account; set DEMO_EMAIL/DEMO_PASSWORD in the env to run those tests.
DEMO_EMAIL = os.getenv("DEMO_EMAIL", "demo@pixelgarage.app")
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "")
# For freshly-registered throwaway users, generate a strong random password when none is provided.
TEST_USER_PASSWORD = os.getenv("TEST_USER_PASSWORD") or ("Qa" + uuid.uuid4().hex[:12] + "!7")


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture()
def api():
    """Fresh unauthenticated session per test."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture()
def demo_client(base_url):
    """Session authenticated as the seeded demo user."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{base_url}/api/auth/login",
               json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert r.status_code == 200, f"demo login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture()
def fresh_user_client(base_url):
    """Register a brand-new user and return an authenticated session."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"test_{uuid.uuid4().hex[:10]}@pixelgarage.io"
    r = s.post(f"{base_url}/api/auth/register",
               json={"email": email, "password": TEST_USER_PASSWORD, "name": "TEST User"})
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    s.email = email  # type: ignore[attr-defined]
    return s


@pytest.fixture(scope="session")
def car_image_b64():
    _repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = '/tmp/car.jpg' if os.path.exists('/tmp/car.jpg') else os.path.join(_repo_root, 'test_reports', 'car.jpg')
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')


@pytest.fixture(scope="session")
def noise_image_b64():
    path = '/tmp/noise.jpg'
    if not os.path.exists(path):
        # generate a small noise jpeg
        from PIL import Image
        import io, random
        img = Image.new("RGB", (64, 64))
        pixels = [(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
                  for _ in range(64 * 64)]
        img.putdata(pixels)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=70)
        with open(path, "wb") as f:
            f.write(buf.getvalue())
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')
