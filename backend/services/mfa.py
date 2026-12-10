"""Admin TOTP MFA helpers (pyotp + Fernet-encrypted secret at rest).

MFA is OPTIONAL: if MFA_FERNET_KEY is unset, `mfa` is None and callers treat
MFA as unavailable (admins simply can't enable it). The TOTP secret is a
password-equivalent shared secret, so it is encrypted at rest; recovery codes
are stored only as peppered SHA-256 hashes.
"""
import base64
import hashlib
import io
import secrets
import time

import pyotp
import qrcode
from cryptography.fernet import Fernet

from core.config import MFA_FERNET_KEY, MFA_ISSUER, MFA_RECOVERY_PEPPER

TOTP_INTERVAL = 30
VALID_WINDOW = 1  # accept the adjacent time-step to tolerate clock drift


class MFAService:
    def __init__(self, fernet_key: str, issuer: str, pepper: str):
        self._fernet = Fernet(fernet_key.encode())
        self.issuer = issuer
        self._pepper = pepper

    def new_secret(self) -> str:
        return pyotp.random_base32()

    def encrypt_secret(self, secret: str) -> str:
        return self._fernet.encrypt(secret.encode()).decode()

    def decrypt_secret(self, enc: str) -> str:
        return self._fernet.decrypt(enc.encode()).decode()

    def otpauth_uri(self, email: str, secret: str) -> str:
        return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=self.issuer)

    def qr_data_url(self, uri: str) -> str:
        img = qrcode.make(uri)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

    def current_step(self) -> int:
        return int(time.time() // TOTP_INTERVAL)

    def verify_totp(self, secret: str, code: str) -> bool:
        return self.matched_step(secret, code) is not None

    def matched_step(self, secret: str, code: str):
        """The time-step this code belongs to (within the drift window), or None.
        Callers claim THIS step so a code can't be replayed in an adjacent window."""
        code = (code or "").strip()
        if not code:
            return None
        totp, now = pyotp.TOTP(secret), self.current_step()
        for step in range(now - VALID_WINDOW, now + VALID_WINDOW + 1):
            if secrets.compare_digest(totp.at(step * TOTP_INTERVAL), code):
                return step
        return None

    def recovery_hash(self, code: str) -> str:
        return hashlib.sha256(f"{self._pepper}:{(code or '').strip()}".encode()).hexdigest()

    def new_recovery_codes(self, n: int = 10):
        codes = [f"{secrets.token_hex(2)}-{secrets.token_hex(2)}-{secrets.token_hex(2)}" for _ in range(n)]
        return codes, [self.recovery_hash(c) for c in codes]


mfa = MFAService(MFA_FERNET_KEY, MFA_ISSUER, MFA_RECOVERY_PEPPER) if MFA_FERNET_KEY else None
